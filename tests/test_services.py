import asyncio
from io import BytesIO
import pytest
from backend.app.ai.providers import Completion, ProviderUnavailable
from backend.app.config import Settings
from backend.app.schemas import TranslationOutput, TranslationRequest
from backend.app.services.media import extract_document, export_docx
from backend.app.services.translation import segment, TranslationService


def test_segmentation_lossless():
    for text in ['Hello\n\nWorld', 'a' * 9000, ('A sentence. ' * 1000) + '\n終わり。', 'Hi\n  indented']:
        parts = segment(text)
        assert ''.join(parts) == text
        assert all(len(p) <= 1200 or p.isspace() for p in parts)


@pytest.mark.asyncio
async def test_retry_and_failover():
    class Broken:
        name = 'gemini'
        async def translate(self, *args):
            raise RuntimeError('sensitive provider error')
    class Working:
        name = 'deep-translator'
        supports_tone = False
        async def translate(self, *args):
            return Completion(TranslationOutput(translated_text='Bonjour', detected_language='en'))
    settings = Settings(_env_file=None, provider_order='gemini,deep-translator', provider_retries=1)
    service = TranslationService(settings, {'gemini': Broken(), 'deep-translator': Working()})
    result = await service.translate(TranslationRequest(text='Hello', target_lang='fr'))
    assert result['fallback'] is True and result['provider_failures'] == 2
    assert result['estimated_cost_usd'] is None and result['warnings']
    with pytest.raises(ProviderUnavailable):
        await service.translate(TranslationRequest(text='Hello', provider='gemini', allow_fallback=False))


@pytest.mark.asyncio
async def test_timeout_bounded():
    class Slow:
        name = 'gemini'
        async def translate(self, *args):
            await asyncio.sleep(0.1)
            raise RuntimeError('done')
    settings = Settings(_env_file=None)
    settings.provider_timeout = 0.01
    service = TranslationService(settings, {'gemini': Slow()})
    with pytest.raises(ProviderUnavailable):
        await service.translate(TranslationRequest(text='Hello'))
    assert len(service.pending) == 1
    await asyncio.sleep(0.15)
    assert not service.pending


def test_document_roundtrip():
    assert extract_document('नमस्ते\n\nWorld'.encode(), '.txt') == 'नमस्ते\n\nWorld'
    content = export_docx('नमस्ते\n\nWorld')
    assert extract_document(content, '.docx') == 'नमस्ते\n\nWorld'
    from docx import Document
    document = Document()
    document.add_paragraph('Before')
    table = document.add_table(rows=1, cols=2)
    table.cell(0, 0).text = 'Left'
    table.cell(0, 1).text = 'Right'
    document.add_paragraph('After')
    stream = BytesIO()
    document.save(stream)
    assert extract_document(stream.getvalue(), '.docx') == 'Before\nLeft\tRight\nAfter'


@pytest.mark.asyncio
async def test_segment_boundaries_keep_spaces():
    class Echo:
        name = 'gemini'
        supports_tone = True
        async def translate(self, text, *args):
            return Completion(TranslationOutput(translated_text=text.strip(), detected_language='en'))
    text = ('A short sentence. ' * 120) + '\n\nDone'
    service = TranslationService(Settings(_env_file=None), {'gemini': Echo()})
    result = await service.translate(TranslationRequest(text=text))
    assert result['translated_text'] == text


def test_deep_translator_deadline(monkeypatch):
    import subprocess
    from backend.app.ai.providers import DeepTranslatorProvider
    def run(*args, **kwargs):
        assert kwargs['timeout'] == 2
        assert 'Hello' in kwargs['input']
        raise subprocess.TimeoutExpired(args[0], 2)
    monkeypatch.setattr(subprocess, 'run', run)
    with pytest.raises(subprocess.TimeoutExpired):
        DeepTranslatorProvider(timeout=2)._translate('Hello', 'en', 'fr')


def test_production_configuration():
    with pytest.raises(ValueError):
        Settings(_env_file=None, environment='production')
    with pytest.raises(ValueError):
        Settings(_env_file=None, environment='production', jwt_secret='x' * 40, database_url='sqlite:///test.db')
    settings = Settings(_env_file=None, environment='production', jwt_secret='x' * 40,
                        database_url='postgres://user:password@db/test')
    assert settings.database_url == 'postgresql+psycopg://user:password@db/test'


def test_disabled_optional_dependency_is_not_advertised(monkeypatch):
    from backend.app.ai import providers

    monkeypatch.setattr(providers, "find_spec", lambda _: None)
    settings = Settings(_env_file=None, enable_deep_translator=True, gemini_api_key='')
    assert 'deep-translator' not in providers.build_providers(settings)


@pytest.mark.asyncio
async def test_provider_cooldown_and_recovery():
    class Model:
        name = 'gemini'
        supports_tone = True
        calls = 0

        async def translate(self, *args):
            self.calls += 1
            if self.calls <= 3:
                raise ProviderUnavailable('busy')
            return Completion(TranslationOutput(translated_text='Bonjour', detected_language='en'))

    model = Model()
    service = TranslationService(Settings(_env_file=None), {'gemini': model})
    req = TranslationRequest(text='Hello', target_lang='fr')
    for _ in range(4):
        with pytest.raises(ProviderUnavailable):
            await service.translate(req)
    assert model.calls == 3
    service.retry_at['gemini'] = 0
    assert (await service.translate(req))['translated_text'] == 'Bonjour'
    assert not service.retry_at


def test_native_ocr_checks_before_decode():
    from fastapi import HTTPException
    from backend.app.services.media import extract_image, image_header

    png = b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR' + (5000).to_bytes(4, 'big') * 2 + bytes(9)
    with pytest.raises(HTTPException) as caught:
        extract_image(png)
    assert caught.value.status_code == 422
    assert image_header(b'\xff\xd8\xff\xc2\x00\x08\x08\x00\x50\x00\x30\x01') == ('image/jpeg', 48, 80)
    with pytest.raises(HTTPException):
        image_header(b'RIFF' + bytes(4) + b'WEBPVP8X' + bytes(4) + b'\x02' + bytes(9))


@pytest.mark.asyncio
async def test_admission_saturation_and_wait_timeout():
    settings = Settings(_env_file=None, translation_queue_size=1, translation_queue_seconds=0.1)
    service = TranslationService(settings, {})
    for _ in range(8):
        await service.admission.acquire()
    req = TranslationRequest(text='hello')
    first = asyncio.create_task(service.translate(req))
    await asyncio.sleep(0)
    with pytest.raises(ProviderUnavailable, match='queue full'):
        await service.translate(req)
    with pytest.raises(ProviderUnavailable, match='queue timeout'):
        await first
    assert service.waiting == 0 and service.rejected == 2
    for _ in range(8):
        service.admission.release()
    assert not service.admission.locked()


@pytest.mark.asyncio
@pytest.mark.parametrize('size', [50, 100, 250])
async def test_fast_provider_burst_keeps_concurrency_bounded(size):
    class Fake:
        name = 'gemini'
        supports_tone = True
        active = peak = 0

        async def translate(self, *args):
            self.active += 1
            self.peak = max(self.peak, self.active)
            await asyncio.sleep(.01)
            self.active -= 1
            return Completion(TranslationOutput(translated_text='Bonjour', detected_language='en'))

    fake = Fake()
    settings = Settings(_env_file=None, translation_queue_size=250, translation_queue_seconds=5)
    service = TranslationService(settings, {'gemini': fake})
    req = TranslationRequest(text='Hello', target_lang='fr')
    results = await asyncio.gather(*(service.translate(req) for _ in range(size)))
    assert all(item['translated_text'] == 'Bonjour' for item in results)
    assert fake.peak == 4 and not service.waiting and not service.pending
