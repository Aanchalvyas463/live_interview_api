from typing import Optional, List
from .base import AIProvider
from .gemini_provider import GeminiProvider
from .openai_provider import OpenAIProvider
from .openrouter_provider import OpenRouterProvider
from .mock_provider import MockProvider
from app.config import settings
import logging

logger = logging.getLogger(__name__)

class ProviderFactory:
    """Manages AI provider selection and fallback"""
    
    _providers = {
        "gemini": GeminiProvider,
        "openai": OpenAIProvider,
        "openrouter": OpenRouterProvider,
        "mock": MockProvider
    }
    
    @classmethod
    async def get_provider(
        cls,
        preferred_provider: Optional[str] = None
    ) -> AIProvider:
        """
        Get an AI provider with automatic fallback
        
        Logic:
        1. Try preferred provider (or default from settings)
        2. If fails, try each fallback provider in order
        3. If all fail, raise exception
        """
        
        # Determine provider order
        provider_order = []
        
        if preferred_provider:
            provider_order.append(preferred_provider)
        
        provider_order.append(settings.DEFAULT_PROVIDER)
        provider_order.extend(settings.FALLBACK_PROVIDERS)
        
        # Remove duplicates while preserving order
        provider_order = list(dict.fromkeys(provider_order))
        
        # Try each provider
        for provider_name in provider_order:
            try:
                logger.info(f"Attempting to use provider: {provider_name}")
                provider = await cls._initialize_provider(provider_name)
                
                # Health check
                if await provider.health_check():
                    logger.info(f"Successfully connected to {provider_name}")
                    return provider
                else:
                    logger.warning(f"Health check failed for {provider_name}")
                    
            except NotImplementedError:
                logger.warning(f"Provider {provider_name} not yet implemented")
                continue
                
            except Exception as e:
                logger.error(f"Failed to initialize {provider_name}: {str(e)}")
                continue
        
        # All providers failed
        raise Exception("All AI providers failed. Cannot conduct interview.")
    
    @classmethod
    async def _initialize_provider(cls, provider_name: str) -> AIProvider:
        """Initialize a specific provider"""
        
        if provider_name not in cls._providers:
            raise ValueError(f"Unknown provider: {provider_name}")
        
        # Get API key from settings (mock provider doesn't need API key)
        if provider_name == "mock":
            api_key = "mock-key"
        else:
            api_key = getattr(settings, f"{provider_name.upper()}_API_KEY")
        
        if not api_key and provider_name != "mock":
            raise ValueError(f"No API key configured for {provider_name}")
        
        # Create provider instance
        provider_class = cls._providers[provider_name]
        return provider_class(api_key)
    
    @classmethod
    async def retry_with_fallback(
        cls,
        operation,
        current_provider: AIProvider,
        *args,
        **kwargs
    ):
        """
        Execute an operation with automatic fallback on failure
        
        Usage:
        result = await ProviderFactory.retry_with_fallback(
            provider.generate_questions,
            provider,
            resume_data,
            job_requirements
        )
        """
        
        # Try current provider first
        try:
            return await operation(*args, **kwargs)
        except Exception as e:
            logger.error(f"Operation failed with {current_provider.provider_name}: {e}")
            
            # Get fallback provider
            logger.info("Attempting fallback to alternative provider...")
            fallback_provider = await cls.get_provider()
            
            # Retry with fallback
            fallback_operation = getattr(fallback_provider, operation.__name__)
            return await fallback_operation(*args, **kwargs)
