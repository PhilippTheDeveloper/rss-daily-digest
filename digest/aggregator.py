"""
RSS feed aggregator for fetching, parsing, and deduplicating feeds
"""
import json
import time
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import List, Dict, Any, Optional
from dataclasses import dataclass, asdict

import feedparser
import httpx
from dateutil import parser as date_parser

from .normalize import make_dedup_key, normalize_url


@dataclass
class FeedItem:
    """Represents a single RSS/Atom item"""
    title: str
    link: str
    description: str
    published_at: datetime
    feed_title: str
    feed_url: str
    dedup_key: str
    guid: Optional[str] = None


@dataclass
class FeedState:
    """State for a single feed"""
    title: str
    last_seen_keys: List[str]
    errors: Optional[str] = None


@dataclass
class AggregatorState:
    """Overall state for the aggregator"""
    last_run_at: str
    recent_keys: List[str]
    feeds: Dict[str, FeedState]


class RSSAggregator:
    """Main aggregator class for fetching and processing RSS feeds"""
    
    def __init__(self, state_file: str = '.state/state.json', max_items: int = 50, lookback_hours: int = 24):
        self.state_file = Path(state_file)
        self.max_items = max_items
        self.lookback_hours = lookback_hours
        self.state = self._load_state()
        
        # HTTP client with timeouts and retries
        self.http_client = httpx.Client(
            timeout=httpx.Timeout(10.0, read=15.0),
            follow_redirects=True,
            headers={
                'User-Agent': 'RSS-Daily-Digest/1.0 (+https://github.com/your-username/rss-daily-digest)'
            }
        )
    
    def _load_state(self) -> AggregatorState:
        """Load state from JSON file"""
        if not self.state_file.exists():
            return AggregatorState(
                last_run_at="",
                recent_keys=[],
                feeds={}
            )
        
        try:
            with open(self.state_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            # Convert feeds dict to FeedState objects
            feeds = {}
            for url, feed_data in data.get('feeds', {}).items():
                feeds[url] = FeedState(
                    title=feed_data.get('title', ''),
                    last_seen_keys=feed_data.get('last_seen_keys', []),
                    errors=feed_data.get('errors')
                )
            
            return AggregatorState(
                last_run_at=data.get('last_run_at', ''),
                recent_keys=data.get('recent_keys', []),
                feeds=feeds
            )
        except Exception as e:
            print(f"Warning: Could not load state file: {e}")
            return AggregatorState(
                last_run_at="",
                recent_keys=[],
                feeds={}
            )
    
    def _save_state(self):
        """Save state to JSON file"""
        self.state_file.parent.mkdir(parents=True, exist_ok=True)
        
        # Convert to dict for JSON serialization
        state_dict = {
            'last_run_at': self.state.last_run_at,
            'recent_keys': self.state.recent_keys,
            'feeds': {}
        }
        
        for url, feed_state in self.state.feeds.items():
            state_dict['feeds'][url] = asdict(feed_state)
        
        with open(self.state_file, 'w', encoding='utf-8') as f:
            json.dump(state_dict, f, indent=2, ensure_ascii=False)
    
    def _parse_datetime(self, date_str: str) -> Optional[datetime]:
        """Parse various date formats to datetime object"""
        if not date_str:
            return None
        
        try:
            # Try feedparser's parsed date first
            parsed = feedparser._parse_date(date_str)
            if parsed:
                return datetime(*parsed[:6], tzinfo=timezone.utc)
        except:
            pass
        
        try:
            # Try dateutil parser
            dt = date_parser.parse(date_str)
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            return dt
        except:
            pass
        
        return None
    
    def _fetch_feed(self, feed_url: str) -> tuple[Optional[feedparser.FeedParserDict], Optional[str]]:
        """Fetch and parse a single RSS/Atom feed"""
        try:
            print(f"Fetching {feed_url}...")
            response = self.http_client.get(feed_url)
            response.raise_for_status()
            
            # Parse the feed
            feed = feedparser.parse(response.content)
            
            if feed.bozo and not feed.entries:
                return None, f"Feed parsing error: {feed.bozo_exception}"
            
            return feed, None
            
        except httpx.TimeoutException:
            return None, "Request timeout"
        except httpx.HTTPStatusError as e:
            return None, f"HTTP {e.response.status_code}: {e.response.reason_phrase}"
        except Exception as e:
            return None, f"Error: {str(e)}"
    
    def _extract_items(self, feed: feedparser.FeedParserDict, feed_url: str) -> List[FeedItem]:
        """Extract items from a parsed feed"""
        items = []
        feed_title = feed.feed.get('title', 'Unknown Feed')
        
        for entry in feed.entries:
            # Get the link
            link = entry.get('link', '')
            if not link:
                continue
            
            # Get GUID
            guid = entry.get('id') or entry.get('guid')
            
            # Create deduplication key
            dedup_key = make_dedup_key(link, guid)
            
            # Skip if we've already seen this item
            if dedup_key in self.state.recent_keys:
                continue
            
            # Parse published date
            published_at = None
            
            # Try different date fields
            for date_field in ['published_parsed', 'updated_parsed', 'created_parsed']:
                if hasattr(entry, date_field) and getattr(entry, date_field):
                    try:
                        parsed_date = getattr(entry, date_field)
                        published_at = datetime(*parsed_date[:6], tzinfo=timezone.utc)
                        break
                    except:
                        continue
            
            # Try string date fields
            if not published_at:
                for date_field in ['published', 'updated', 'created']:
                    date_str = entry.get(date_field)
                    if date_str:
                        published_at = self._parse_datetime(date_str)
                        if published_at:
                            break
            
            # Use current time if no date found
            if not published_at:
                published_at = datetime.now(timezone.utc)
            
            # Check if this is a first run and apply lookback
            if not self.state.last_run_at:
                lookback_cutoff = datetime.now(timezone.utc) - timedelta(hours=self.lookback_hours)
                if published_at < lookback_cutoff:
                    continue
            else:
                # Check if item is newer than last run
                try:
                    last_run = datetime.fromisoformat(self.state.last_run_at.replace('Z', '+00:00'))
                    if published_at <= last_run:
                        continue
                except:
                    pass
            
            # Extract description/summary
            description = ''
            for desc_field in ['summary', 'description', 'content']:
                if hasattr(entry, desc_field):
                    desc = getattr(entry, desc_field)
                    if isinstance(desc, list) and desc:
                        desc = desc[0]
                    if isinstance(desc, dict) and 'value' in desc:
                        desc = desc['value']
                    if desc and isinstance(desc, str):
                        description = desc
                        break
            
            # Clean up description
            if description:
                # Remove HTML tags for now (basic cleanup)
                import re
                description = re.sub(r'<[^>]+>', '', description)
                description = description.strip()
                # Truncate to reasonable length
                if len(description) > 280:
                    description = description[:277] + '...'
            
            item = FeedItem(
                title=entry.get('title', 'Untitled'),
                link=link,
                description=description,
                published_at=published_at,
                feed_title=feed_title,
                feed_url=feed_url,
                dedup_key=dedup_key,
                guid=guid
            )
            
            items.append(item)
        
        return items
    
    def fetch_and_process(self, feed_urls: List[str]) -> List[FeedItem]:
        """Fetch and process all feeds, returning new items"""
        all_items = []
        
        for feed_url in feed_urls:
            feed, error = self._fetch_feed(feed_url)
            
            if error:
                # Update feed state with error
                if feed_url in self.state.feeds:
                    self.state.feeds[feed_url].errors = error
                else:
                    self.state.feeds[feed_url] = FeedState(
                        title='Unknown Feed',
                        last_seen_keys=[],
                        errors=error
                    )
                print(f"Error fetching {feed_url}: {error}")
                continue
            
            # Update feed state with success
            feed_title = feed.feed.get('title', 'Unknown Feed')
            if feed_url in self.state.feeds:
                self.state.feeds[feed_url].title = feed_title
                self.state.feeds[feed_url].errors = None
            else:
                self.state.feeds[feed_url] = FeedState(
                    title=feed_title,
                    last_seen_keys=[],
                    errors=None
                )
            
            # Extract items
            items = self._extract_items(feed, feed_url)
            all_items.extend(items)
            
            # Update last seen keys for this feed
            feed_keys = [item.dedup_key for item in items]
            self.state.feeds[feed_url].last_seen_keys.extend(feed_keys)
            
            # Keep only last 500 keys per feed
            if len(self.state.feeds[feed_url].last_seen_keys) > 500:
                self.state.feeds[feed_url].last_seen_keys = self.state.feeds[feed_url].last_seen_keys[-500:]
        
        # Deduplicate across all feeds
        seen_keys = set()
        unique_items = []
        for item in all_items:
            if item.dedup_key not in seen_keys:
                seen_keys.add(item.dedup_key)
                unique_items.append(item)
        
        # Sort by published date (newest first)
        unique_items.sort(key=lambda x: x.published_at, reverse=True)
        
        # Limit to max items
        unique_items = unique_items[:self.max_items]
        
        return unique_items
    
    def update_state(self, items: List[FeedItem]):
        """Update state with processed items"""
        # Update recent keys
        new_keys = [item.dedup_key for item in items]
        self.state.recent_keys.extend(new_keys)
        
        # Keep only last 2000 keys globally
        if len(self.state.recent_keys) > 2000:
            self.state.recent_keys = self.state.recent_keys[-2000:]
        
        # Update last run time
        self.state.last_run_at = datetime.now(timezone.utc).isoformat()
        
        # Save state
        self._save_state()
    
    def __del__(self):
        """Clean up HTTP client"""
        if hasattr(self, 'http_client'):
            self.http_client.close()
