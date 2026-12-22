"""Single synthetic check. Never log keys or provider bodies."""
import asyncio
import os
import sys


async def run():
    from backend.app.ai.providers import GeminiProvider
    from backend.app.config import get_settings
    provider = GeminiProvider(get_settings())
    try:
        result = await provider.translate('Good morning', 'en', 'hi', 'formal')
        return any('\u0900' <= c <= '\u097f' for c in result.output.translated_text)
    finally:
        await provider.client.aio.aclose()
        provider.client.close()


if __name__ == '__main__':
    if not os.environ.get('GEMINI_API_KEY'):
        sys.exit('GEMINI_API_KEY not configured')
    try:
        ok = asyncio.run(run())
    except Exception:
        sys.exit('Gemini translation failed. Check model, key and quota.')
    if not ok:
        sys.exit('Unexpected translation script')
    print('PASS live Gemini English to Hindi structured output')
