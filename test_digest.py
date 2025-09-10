#!/usr/bin/env python3
"""
Test script for RSS Daily Digest
"""
import os
import sys
from pathlib import Path

# Add the current directory to Python path
sys.path.insert(0, str(Path(__file__).parent))

from digest.aggregator import RSSAggregator
from digest.emailer import EmailSender


def test_aggregator():
    """Test the aggregator with sample feeds"""
    print("Testing RSS Aggregator...")
    
    # Sample feeds for testing
    test_feeds = [
        "https://feeds.feedburner.com/oreilly/radar",
        "https://blog.codinghorror.com/rss/",
        "https://realpython.com/feed/"
    ]
    
    aggregator = RSSAggregator(
        state_file='.state/test_state.json',
        max_items=5,
        lookback_hours=24
    )
    
    print(f"Fetching {len(test_feeds)} test feeds...")
    items = aggregator.fetch_and_process(test_feeds)
    
    print(f"Found {len(items)} items")
    for item in items[:3]:  # Show first 3 items
        print(f"  - {item.title} ({item.feed_title})")
    
    return items


def test_emailer(items):
    """Test the emailer with sample items"""
    print("\nTesting Email Renderer...")
    
    emailer = EmailSender()
    html_content, text_content = emailer.render_email(items)
    
    print(f"Generated HTML email: {len(html_content)} characters")
    print(f"Generated text email: {len(text_content)} characters")
    
    # Save test outputs
    os.makedirs('.state', exist_ok=True)
    with open('.state/test_email.html', 'w', encoding='utf-8') as f:
        f.write(html_content)
    with open('.state/test_email.txt', 'w', encoding='utf-8') as f:
        f.write(text_content)
    
    print("Test emails saved to .state/test_email.html and .state/test_email.txt")


def main():
    """Run all tests"""
    print("RSS Daily Digest - Test Suite")
    print("=" * 40)
    
    try:
        # Test aggregator
        items = test_aggregator()
        
        if items:
            # Test emailer
            test_emailer(items)
            print("\n✅ All tests completed successfully!")
        else:
            print("\n⚠️  No items found - this might be normal for the first run")
            
    except Exception as e:
        print(f"\n❌ Test failed: {e}")
        import traceback
        traceback.print_exc()
        return 1
    
    return 0


if __name__ == '__main__':
    sys.exit(main())
