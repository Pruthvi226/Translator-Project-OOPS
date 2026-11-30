"""Optional Apache-licensed English-to-Hindi inference from a pinned local cache."""
import asyncio
import threading

from .providers import Completion, ProviderUnavailable
from ..schemas import TranslationOutput


class MarianProvider:
    name = "marian"
    model_id = "Helsinki-NLP/opus-mt-en-hi"
    revision = "75d7f7c9232b2891c7d65fe4ef635616c72be867"
    supports_tone = False
    pairs = (("en", "hi"),)

    def __init__(self):
        self.lock = threading.Lock()
        self.model = None

    def _translate(self, text, src, target):
        if (src, target) not in self.pairs:
            raise ProviderUnavailable("Marian supports explicit English to Hindi")
        import torch
        from transformers import AutoModelForSeq2SeqLM, AutoTokenizer

        with self.lock, torch.inference_mode():
            if self.model is None:
                tokenizer = AutoTokenizer.from_pretrained(self.model_id, revision=self.revision, local_files_only=True)
                model = AutoModelForSeq2SeqLM.from_pretrained(
                    self.model_id, revision=self.revision, local_files_only=True, weights_only=True).eval()
                self.tokenizer, self.model = tokenizer, model
            inputs = self.tokenizer(text, return_tensors="pt", truncation=False)
            if inputs.input_ids.shape[-1] > 256:
                raise ProviderUnavailable("Marian input exceeds the token limit")
            generated = self.model.generate(**inputs, num_beams=1, max_new_tokens=256)
            output = self.tokenizer.decode(generated[0], skip_special_tokens=True)
        return Completion(TranslationOutput(translated_text=output, detected_language="en"),
                          inputs.input_ids.shape[-1], generated.shape[-1] - 1)

    async def translate(self, text, src, target, tone):
        return await asyncio.to_thread(self._translate, text, src, target)
