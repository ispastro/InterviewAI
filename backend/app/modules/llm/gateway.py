import json
import logging
import time
from typing import Dict, Any, Optional, AsyncIterator
from dataclasses import dataclass

from .client import llm_client
from app.core.cache import get_llm_cache
from app.core.exceptions import AIServiceError

logger = logging.getLogger(__name__)


@dataclass
class GatewayMetrics:
    """Metrics for monitoring gateway performance."""
    total_requests: int = 0
    cache_hits: int = 0
    cache_misses: int = 0
    api_calls: int = 0
    total_latency_ms: float = 0.0
    cache_latency_ms: float = 0.0
    api_latency_ms: float = 0.0
    errors: int = 0
    
    @property
    def cache_hit_rate(self) -> float:
        """Calculate cache hit rate as percentage."""
        if self.total_requests == 0:
            return 0.0
        return (self.cache_hits / self.total_requests) * 100
    
    @property
    def avg_latency_ms(self) -> float:
        """Calculate average latency."""
        if self.total_requests == 0:
            return 0.0
        return self.total_latency_ms / self.total_requests
    
    @property
    def avg_cache_latency_ms(self) -> float:
        """Calculate average cache latency."""
        if self.cache_hits == 0:
            return 0.0
        return self.cache_latency_ms / self.cache_hits
    
    @property
    def avg_api_latency_ms(self) -> float:
        """Calculate average API latency."""
        if self.api_calls == 0:
            return 0.0
        return self.api_latency_ms / self.api_calls
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert metrics to dictionary."""
        return {
            "total_requests": self.total_requests,
            "cache_hits": self.cache_hits,
            "cache_misses": self.cache_misses,
            "cache_hit_rate": round(self.cache_hit_rate, 2),
            "api_calls": self.api_calls,
            "errors": self.errors,
            "avg_latency_ms": round(self.avg_latency_ms, 2),
            "avg_cache_latency_ms": round(self.avg_cache_latency_ms, 2),
            "avg_api_latency_ms": round(self.avg_api_latency_ms, 2)
        }


class LLMGateway:
    """
    Gateway layer that orchestrates LLM Client and Cache.
    
    Features:
    - Automatic cache checking (transparent to caller)
    - Metrics tracking (hits, misses, latency)
    - Batch processing support
    - Cache warming capabilities
    - Unified error handling
    """
    
    def __init__(self):
        """Initialize the gateway."""
        self.metrics = GatewayMetrics()
        logger.info("LLM Gateway initialized")
    
    async def completion(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        use_cache: bool = True,
        cache_ttl: Optional[int] = None
    ) -> str:
        """
        Get text completion with automatic caching.
        
        This is the main method - it handles cache checking and API calls automatically.
        
        Args:
            prompt: The user prompt
            system_prompt: Optional system prompt
            temperature: Temperature setting
            max_tokens: Max tokens setting
            use_cache: Whether to use cache (default: True)
            cache_ttl: Custom TTL for this request (optional)
            
        Returns:
            Completion text
            
        Raises:
            AIServiceError: If both cache and API fail
        """
        start_time = time.time()
        self.metrics.total_requests += 1
        
        try:
            cache = get_llm_cache()
            
            # Step 1: Try cache first (if enabled)
            if use_cache and cache.redis.enabled:
                cache_start = time.time()
                cached = await cache.get(
                    prompt=prompt,
                    system_prompt=system_prompt,
                    temperature=temperature,
                    max_tokens=max_tokens,
                    model=llm_client.model
                )
                cache_elapsed = (time.time() - cache_start) * 1000
                
                if cached:
                    # Cache HIT
                    self.metrics.cache_hits += 1
                    self.metrics.cache_latency_ms += cache_elapsed
                    total_elapsed = (time.time() - start_time) * 1000
                    self.metrics.total_latency_ms += total_elapsed
                    
                    logger.info(f"Gateway: Cache HIT ({cache_elapsed:.1f}ms)")
                    return cached
                
                # Cache MISS
                self.metrics.cache_misses += 1
                logger.debug(f"Gateway: Cache MISS ({cache_elapsed:.1f}ms)")
            
            # Step 2: Call API
            api_start = time.time()
            response = await llm_client.chat_completion(
                prompt=prompt,
                system_prompt=system_prompt,
                temperature=temperature,
                max_tokens=max_tokens
            )
            api_elapsed = (time.time() - api_start) * 1000
            
            self.metrics.api_calls += 1
            self.metrics.api_latency_ms += api_elapsed
            
            logger.info(f"Gateway: API call completed ({api_elapsed:.1f}ms)")
            
            # Step 3: Cache the response (if enabled)
            if use_cache and cache.redis.enabled:
                await cache.set(
                    prompt=prompt,
                    response=response,
                    system_prompt=system_prompt,
                    temperature=temperature,
                    max_tokens=max_tokens,
                    model=llm_client.model,
                    ttl=cache_ttl
                )
            
            # Update metrics
            total_elapsed = (time.time() - start_time) * 1000
            self.metrics.total_latency_ms += total_elapsed
            
            return response
            
        except Exception as e:
            self.metrics.errors += 1
            logger.error(f"Gateway completion error: {str(e)}")
            raise AIServiceError(f"Gateway completion failed: {str(e)}")
    
    async def completion_json(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        use_cache: bool = True,
        cache_ttl: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        Get JSON completion with automatic caching.
        
        Args:
            prompt: The user prompt
            system_prompt: Optional system prompt
            temperature: Temperature setting
            max_tokens: Max tokens setting
            use_cache: Whether to use cache (default: True)
            cache_ttl: Custom TTL for this request (optional)
            
        Returns:
            Parsed JSON dictionary
            
        Raises:
            AIServiceError: If both cache and API fail, or JSON parsing fails
        """
        # Get text response (with caching)
        content = await self.completion(
            prompt=prompt,
            system_prompt=system_prompt,
            temperature=temperature,
            max_tokens=max_tokens,
            use_cache=use_cache,
            cache_ttl=cache_ttl
        )
        
        # Parse JSON
        try:
            return llm_client._parse_json_response(content)
        except json.JSONDecodeError as e:
            logger.error(f"Gateway JSON parse error: {content[:200]}")
            raise AIServiceError(f"Invalid JSON response: {str(e)}")
    
    def get_metrics(self) -> Dict[str, Any]:
        """
        Get gateway performance metrics.
        
        Returns:
            Dictionary with metrics
        """
        return self.metrics.to_dict()
    
    async def completion_stream(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        use_cache: bool = True,
        cache_ttl: Optional[int] = None
    ) -> AsyncIterator[str]:
        """
        Stream completion with automatic caching.
        
        Note: Streaming responses are NOT cached during generation,
        but the final complete response IS cached for future requests.
        
        Args:
            prompt: User prompt
            system_prompt: Optional system prompt
            temperature: Temperature setting
            max_tokens: Max tokens
            use_cache: Check cache before streaming
            cache_ttl: Custom TTL for caching final response
            
        Yields:
            Text chunks as they arrive
        """
        start_time = time.time()
        self.metrics.total_requests += 1
        
        try:
            cache = get_llm_cache()
            
            # Step 1: Check cache first
            if use_cache and cache.redis.enabled:
                cache_start = time.time()
                cached = await cache.get(
                    prompt=prompt,
                    system_prompt=system_prompt,
                    temperature=temperature,
                    max_tokens=max_tokens,
                    model=llm_client.model
                )
                cache_elapsed = (time.time() - cache_start) * 1000
                
                if cached:
                    # Cache HIT - yield entire cached response at once
                    self.metrics.cache_hits += 1
                    self.metrics.cache_latency_ms += cache_elapsed
                    total_elapsed = (time.time() - start_time) * 1000
                    self.metrics.total_latency_ms += total_elapsed
                    
                    logger.info(f"Gateway Stream: Cache HIT ({cache_elapsed:.1f}ms)")
                    yield cached
                    return
                
                # Cache MISS
                self.metrics.cache_misses += 1
                logger.debug(f"Gateway Stream: Cache MISS ({cache_elapsed:.1f}ms)")
            
            # Step 2: Stream from API
            api_start = time.time()
            accumulated_response = ""
            
            async for chunk in llm_client.chat_completion_stream(
                prompt=prompt,
                system_prompt=system_prompt,
                temperature=temperature,
                max_tokens=max_tokens
            ):
                accumulated_response += chunk
                yield chunk
            
            api_elapsed = (time.time() - api_start) * 1000
            self.metrics.api_calls += 1
            self.metrics.api_latency_ms += api_elapsed
            
            logger.info(f"Gateway Stream: API completed ({api_elapsed:.1f}ms)")
            
            # Step 3: Cache the complete response
            if use_cache and cache.redis.enabled and accumulated_response:
                await cache.set(
                    prompt=prompt,
                    response=accumulated_response,
                    system_prompt=system_prompt,
                    temperature=temperature,
                    max_tokens=max_tokens,
                    model=llm_client.model,
                    ttl=cache_ttl
                )
            
            # Update metrics
            total_elapsed = (time.time() - start_time) * 1000
            self.metrics.total_latency_ms += total_elapsed
            
        except Exception as e:
            self.metrics.errors += 1
            logger.error(f"Gateway stream error: {str(e)}")
            raise AIServiceError(f"Gateway stream failed: {str(e)}")


# Singleton instance
llm_gateway = LLMGateway()
