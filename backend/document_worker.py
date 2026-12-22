import asyncio
from .app.services import distributed
from .app.services.translation import TranslationService
from .app.config import get_settings
from .app.ai.providers import build_providers
from .app.schemas import TranslationRequest


def processor(service):
    async def process(key, owner, token, data):
        return await service.translate(TranslationRequest(**data['request']))
    return process


if __name__ == '__main__':
    settings = get_settings()
    service = TranslationService(settings, build_providers(settings))
    asyncio.run(distributed.work(processor(service)))
