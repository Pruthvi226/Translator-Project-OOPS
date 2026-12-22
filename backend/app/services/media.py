from functools import lru_cache
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
import os
import subprocess
import sys
import zipfile
from fastapi import HTTPException, UploadFile
from ..ai.providers import ProviderUnavailable

IMAGE_TYPES = {'.png': 'image/png', '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.webp': 'image/webp'}
AUDIO_TYPES = {'.wav': 'audio/wav', '.mp3': 'audio/mpeg', '.m4a': 'audio/mp4', '.ogg': 'audio/ogg', '.webm': 'audio/webm', '.flac': 'audio/flac'}
DOC_TYPES = {'.txt': 'text/plain', '.pdf': 'application/pdf', '.docx': 'application/vnd.openxmlformats-officedocument.wordprocessingml.document'}


async def read_upload(file: UploadFile, allowed, limit):
    try:
        suffix = Path(file.filename or '').suffix.lower()
        if suffix not in allowed:
            raise HTTPException(415, 'Unsupported file type')
        valid_types = {allowed[suffix], 'application/octet-stream'}
        if suffix == '.wav':
            valid_types.add('audio/x-wav')
        if suffix == '.m4a':
            valid_types.add('audio/x-m4a')
        if suffix == '.flac':
            valid_types.add('audio/x-flac')
        if file.content_type not in valid_types:
            raise HTTPException(415, 'File extension and content type do not match')
        data = await file.read(limit + 1)
        if not data or len(data) > limit:
            raise HTTPException(413, 'File is empty or exceeds upload limit')
        return data, suffix
    finally:
        await file.close()


def image_header(data):
    """Read dimensions before starting the decoder. Accept single-frame inputs."""
    if data.startswith(b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR') and len(data) >= 33:
        return 'image/png', int.from_bytes(data[16:20], 'big'), int.from_bytes(data[20:24], 'big')
    if data.startswith(b'RIFF') and data[8:12] == b'WEBP' and len(data) >= 30:
        kind = data[12:16]
        if kind == b'VP8X' and not data[20] & 2:
            return 'image/webp', 1 + int.from_bytes(data[24:27], 'little'), 1 + int.from_bytes(data[27:30], 'little')
        if kind == b'VP8L' and data[20] == 47:
            packed = int.from_bytes(data[21:25], 'little')
            return 'image/webp', 1 + (packed & 16383), 1 + ((packed >> 14) & 16383)
        if kind == b'VP8 ' and data[23:26] == b'\x9d\x01\x2a':
            return 'image/webp', int.from_bytes(data[26:28], 'little') & 16383, int.from_bytes(data[28:30], 'little') & 16383
    if data.startswith(b'\xff\xd8'):
        offset = 2
        while offset + 9 <= len(data) and data[offset] == 255:
            marker = data[offset + 1]
            if marker == 255:
                offset += 1
                continue
            size = int.from_bytes(data[offset + 2:offset + 4], 'big')
            if size < 2 or offset + 2 + size > len(data) or marker in (217, 218):
                break
            if marker in (192, 193, 194) and size >= 8:
                return ('image/jpeg', int.from_bytes(data[offset + 7:offset + 9], 'big'),
                        int.from_bytes(data[offset + 5:offset + 7], 'big'))
            offset += 2 + size
    raise HTTPException(422, 'Unsupported image header')


def extract_image(data, language='eng', suffix=None):
    mime, width, height = image_header(data)
    if (not width or not height or width * height > 20_000_000 or max(width, height) > 32767
            or (suffix is not None and IMAGE_TYPES.get(suffix) != mime)):
        raise HTTPException(422, 'Invalid image format or dimensions')
    if not language.replace('_', '').isalpha():
        raise HTTPException(422, 'Invalid OCR language')
    try:
        # Isolate native decoding. Bound CPU and address space in the child only.
        cmd = ['tesseract', 'stdin', 'stdout', '-l', language, '--psm', '3']
        if sys.platform.startswith('linux'):
            cmd = [sys.executable, '-I', '-c',
                   'import resource,os,sys; resource.setrlimit(resource.RLIMIT_AS,(536870912,536870912)); '
                   'resource.setrlimit(resource.RLIMIT_CPU,(25,26)); os.execvp(sys.argv[1],sys.argv[1:])', *cmd]
        result = subprocess.run(cmd, input=data, capture_output=True, timeout=30,
                                env={'PATH': os.environ.get('PATH', os.defpath),
                                     'OMP_THREAD_LIMIT': '1'})
    except (OSError, subprocess.TimeoutExpired):
        raise ProviderUnavailable('OCR unavailable or timed out') from None
    if result.returncode and b'Failed loading language' in result.stderr:
        raise ProviderUnavailable('OCR language pack unavailable')
    text = result.stdout.decode('utf8', errors='replace').strip()
    if result.returncode or not text or len(text) > 50000:
        raise HTTPException(422, 'Cannot read image or extracted text exceeds limit')
    return text


@lru_cache(maxsize=1)
def whisper_model(model_name):
    from faster_whisper import WhisperModel
    return WhisperModel(model_name, device='cpu', compute_type='int8')


def transcribe(data, suffix, model_name):
    import av
    with TemporaryDirectory(prefix='fluentflow-') as directory:
        path = Path(directory) / ('audio' + suffix)
        path.write_bytes(data)
        try:
            # Decode a bounded duration before invoking a costly model.
            with av.open(str(path)) as audio:
                streams = [s for s in audio.streams if s.type == 'audio']
                if not streams:
                    raise ValueError('No audio stream')
                duration = audio.duration / av.time_base if audio.duration else None
                if duration is None or duration > 300:
                    raise ValueError('Unknown or excessive duration')
        except Exception:
            raise HTTPException(422, 'Audio must decode successfully and be at most 5 minutes') from None
        segments, info = whisper_model(model_name).transcribe(str(path), beam_size=3, vad_filter=True)
        text = ' '.join(s.text.strip() for s in segments).strip()
        if not text:
            raise HTTPException(422, 'No speech detected')
        return {'transcription': text, 'detected_language': info.language}


def synthesize(text, language):
    from gtts import gTTS
    from gtts.lang import tts_langs
    if language not in tts_langs():
        raise HTTPException(422, 'Speech synthesis does not support this language')
    stream = BytesIO()
    gTTS(text=text, lang=language, timeout=(5, 25)).write_to_fp(stream)
    return stream.getvalue()


def extract_document(data, suffix):
    """Paragraph-level structure, not arbitrary PDF visual layout."""
    try:
        if suffix == '.txt':
            text = data.decode('utf-8-sig')
            blocks = text.split('\n')
        elif suffix == '.pdf':
            from pypdf import PdfReader
            if not data.startswith(b'%PDF-'):
                raise ValueError('Not a PDF')
            reader = PdfReader(BytesIO(data))
            if reader.is_encrypted or len(reader.pages) > 100:
                raise ValueError('Encrypted or too many pages')
            blocks = [(page.extract_text() or '') for page in reader.pages]
        else:
            from docx import Document
            from docx.text.paragraph import Paragraph
            with zipfile.ZipFile(BytesIO(data)) as archive:
                if sum(f.file_size for f in archive.infolist()) > 30_000_000:
                    raise ValueError('Expanded document too large')
                if len(archive.infolist()) > 2000:
                    raise ValueError('Too many archive entries')
            document = Document(BytesIO(data))
            blocks = []
            for block in document.iter_inner_content():
                if isinstance(block, Paragraph):
                    blocks.append(block.text)
                else:
                    for row in block.rows:
                        blocks.append('\t'.join(cell.text for cell in row.cells))
        text = '\n'.join(blocks)
        if not text.strip() or len(text) > 50000:
            raise ValueError('Empty or too long')
        return text
    except Exception:
        raise HTTPException(422, 'Document must contain 1–50,000 text characters, be unencrypted, and have at most 100 PDF pages') from None


def export_docx(text):
    from docx import Document
    document = Document()
    for line in text.split('\n'):
        document.add_paragraph(line)
    stream = BytesIO()
    document.save(stream)
    return stream.getvalue()
