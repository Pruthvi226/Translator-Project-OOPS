import asyncio
import logging
import re
from time import perf_counter
from ..ai.providers import ProviderUnavailable

logger = logging.getLogger('fluentflow')


def segment(text, limit=1200):
    """Lossless paragraph/line segmentation, then sentence/space boundaries."""
    result = []
    for block in re.split(r'(\n+)', text):
        if not block:
            continue
        if block.isspace():
            result.append(block)
            continue
        while len(block) > limit:
            boundary = max(block.rfind('. ', 0, limit), block.rfind('。', 0, limit),
                           block.rfind(' ', 0, limit))
            boundary = boundary + 1 if boundary > limit // 2 else limit
            result.append(block[:boundary])
            block = block[boundary:]
        if block:
            result.append(block)
    return result


class TranslationService:
    def __init__(self, settings, providers):
        self.settings = settings
        self.providers = providers
        self.gate = asyncio.Semaphore(4)
        self.pending = set()
        self.admission = asyncio.Semaphore(8)
        self.waiting = 0
        self.rejected = 0
        self.failures = {}
        self.retry_at = {}
        self.probing = set()
        self.skipped = 0

    def available(self, name):
        if name not in self.retry_at:
            return True
        if self.retry_at[name] > perf_counter() or name in self.probing:
            self.skipped += 1
            return False
        self.probing.add(name)
        return True

    async def _call(self, provider, text, req):
        # Gate remains held until the actual task finishes, including timed out threads.
        async with self.gate:
            return await provider.translate(text, req.src_lang, req.target_lang, req.tone)

    def _spawn(self, provider, text, req):
        if len(self.pending) >= 8:
            raise ProviderUnavailable('Translation capacity reached; retry shortly')
        task = asyncio.create_task(self._call(provider, text, req))
        self.pending.add(task)

        def consume(done):
            self.pending.discard(done)
            if not done.cancelled():
                done.exception()

        task.add_done_callback(consume)
        return task

    async def experimental_call(self, provider, req):
        task = self._spawn(provider, req.text, req)
        return await asyncio.wait_for(asyncio.shield(task), self.settings.provider_timeout)

    async def translate(self, req):
        started = perf_counter()
        if self.admission.locked() and self.waiting >= self.settings.translation_queue_size:
            self.rejected += 1
            raise ProviderUnavailable('Translation queue full; retry shortly')
        self.waiting += 1
        try:
            async with asyncio.timeout(self.settings.translation_queue_seconds):
                await self.admission.acquire()
        except TimeoutError:
            self.rejected += 1
            raise ProviderUnavailable('Translation queue timeout; retry shortly') from None
        finally:
            self.waiting -= 1
        try:
            async with asyncio.timeout(120):
                return await self._translate(req, started)
        except TimeoutError:
            raise ProviderUnavailable('Translation deadline exceeded') from None
        finally:
            self.admission.release()

    async def _translate(self, req, started):
        if len(self.pending) >= 8:
            self.rejected += 1
            raise ProviderUnavailable('Translation capacity reached; retry shortly')
        order = [p.strip() for p in self.settings.provider_order.split(',') if p.strip()]
        if req.provider != 'auto':
            order = [req.provider] + ([p for p in order if p != req.provider] if req.allow_fallback else [])
        elif not req.allow_fallback:
            order = order[:1]
        candidates = [self.providers[p] for p in dict.fromkeys(order) if p in self.providers
                      and ((req.src_lang, req.target_lang) in getattr(self.providers[p], 'pairs', ())
                           or not hasattr(self.providers[p], 'pairs'))]
        if not candidates:
            raise ProviderUnavailable('No configured translation provider supports this selection')
        failures = 0
        output, used, warnings = [], [], []
        input_tokens = output_tokens = 0
        costs = []
        detected = req.src_lang
        for chunk in segment(req.text, limit=400 if any(p.name in {'marian', 'nllb'} for p in candidates) else 1200):
            if chunk.isspace():
                output.append(chunk)
                continue
            completed = False
            for provider in candidates:
                if not self.available(provider.name):
                    continue
                for attempt in range(self.settings.provider_retries + 1):
                    try:
                        task = self._spawn(provider, chunk, req)
                        result = await asyncio.wait_for(asyncio.shield(task), self.settings.provider_timeout)
                        leading = chunk[:len(chunk) - len(chunk.lstrip())]
                        trailing = chunk[len(chunk.rstrip()):]
                        output.append(leading + result.output.translated_text.strip() + trailing)
                        detected = result.output.detected_language
                        used.append(provider.name)
                        input_tokens += result.input_tokens
                        output_tokens += result.output_tokens
                        costs.append(result.estimated_cost_usd)
                        if not provider.supports_tone:
                            warnings.append(f'{provider.name} does not support tone control.')
                        self.failures.pop(provider.name, None)
                        self.retry_at.pop(provider.name, None)
                        completed = True
                        break
                    except asyncio.CancelledError:
                        self.probing.discard(provider.name)
                        raise
                    except Exception as exc:
                        failures += 1
                        logger.warning('provider_failure', extra={'provider': provider.name, 'error_type': type(exc).__name__})
                        if getattr(exc, "code", None) != 400:
                            n = self.failures.get(provider.name, 0) + 1
                            self.failures[provider.name] = n
                            if n >= 3 or getattr(exc, "code", None) == 429:
                                self.retry_at[provider.name] = perf_counter() + 30
                                break
                        if isinstance(exc, (TimeoutError, ProviderUnavailable)) or getattr(exc, "code", None) in {400, 401, 403, 404, 429}:
                            break
                        if attempt < self.settings.provider_retries:
                            try:
                                await asyncio.sleep(0.2 * 2**attempt)
                            except asyncio.CancelledError:
                                self.probing.discard(provider.name)
                                raise
                self.probing.discard(provider.name)
                if completed:
                    break
            if not completed:
                raise ProviderUnavailable('Translation providers are temporarily unavailable')
        return {'translated_text': ''.join(output), 'detected_language': detected,
                'providers': sorted(set(used)), 'fallback': bool(used and any(p != order[0] for p in used)),
                'provider_failures': failures, 'latency_ms': round((perf_counter() - started) * 1000, 2),
                'input_tokens': input_tokens, 'output_tokens': output_tokens,
                'estimated_cost_usd': sum(costs) if costs and all(c is not None for c in costs) else None,
                'warnings': sorted(set(warnings))}
