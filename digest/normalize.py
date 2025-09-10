"""
URL normalization and hashing utilities
"""
import hashlib
import re
from urllib.parse import urlparse, urlunparse, parse_qs, urlencode


def normalize_url(url: str) -> str:
    """
    Normalize URL for deduplication:
    - Lowercase scheme/host
    - Remove fragments (#...)
    - Drop tracking params: utm_*, gclid, fbclid, ref, mc_cid, mc_eid
    - Sort remaining query params
    - Trim trailing slash
    """
    if not url:
        return ""
    
    try:
        parsed = urlparse(url)
        
        # Lowercase scheme and host
        scheme = parsed.scheme.lower()
        netloc = parsed.netloc.lower()
        
        # Remove fragment
        fragment = ""
        
        # Clean query parameters
        query_params = parse_qs(parsed.query, keep_blank_values=True)
        
        # Remove tracking parameters
        tracking_params = {
            'utm_source', 'utm_medium', 'utm_campaign', 'utm_term', 'utm_content',
            'gclid', 'fbclid', 'ref', 'mc_cid', 'mc_eid', 'utm_id', 'utm_source_platform',
            'utm_creative_format', 'utm_marketing_tactic', 'fb_action_ids', 'fb_action_types',
            'fb_source', 'action_object_map', 'action_type_map', 'action_ref_map'
        }
        
        cleaned_params = {}
        for key, values in query_params.items():
            if key.lower() not in tracking_params:
                cleaned_params[key] = values
        
        # Sort query parameters
        sorted_params = sorted(cleaned_params.items())
        query = urlencode(sorted_params, doseq=True)
        
        # Remove trailing slash from path (except for root)
        path = parsed.path
        if path.endswith('/') and path != '/':
            path = path.rstrip('/')
        
        # Reconstruct URL
        normalized = urlunparse((scheme, netloc, path, parsed.params, query, fragment))
        
        return normalized
        
    except Exception as e:
        print(f"Warning: Could not normalize URL '{url}': {e}")
        return url


def make_dedup_key(url: str, guid: str = None) -> str:
    """
    Create a deduplication key from URL or GUID.
    Returns SHA-256 hash of normalized URL, or GUID if URL is not available.
    """
    normalized_url = normalize_url(url)
    
    if normalized_url:
        key_string = f"url:{normalized_url}"
    elif guid:
        key_string = f"guid:{guid}"
    else:
        # Fallback to original URL if available
        key_string = f"url:{url}" if url else "unknown"
    
    return f"sha256:{hashlib.sha256(key_string.encode('utf-8')).hexdigest()}"
