#!/usr/bin/env python3
"""
RSS Daily Digest - Main entry point
"""
import argparse
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

from .aggregator import RSSAggregator
from .emailer import EmailSender
from .opml_import import OPMLImporter


def load_feeds_from_inputs(feeds_input: str, feeds_yaml: str = None, feeds_opml: str = None) -> list[str]:
    """Load feed URLs from various sources in order of preference."""
    feeds = []
    
    # 1. From workflow_dispatch input (highest priority)
    if feeds_input and feeds_input.strip():
        feeds.extend([url.strip() for url in feeds_input.split('\n') if url.strip()])
    
    # 2. From feeds.yml
    if feeds_yaml and os.path.exists(feeds_yaml):
        try:
            import yaml
            with open(feeds_yaml, 'r') as f:
                config = yaml.safe_load(f)
                if isinstance(config, dict) and 'feeds' in config:
                    feeds.extend(config['feeds'])
                elif isinstance(config, list):
                    feeds.extend(config)
        except ImportError:
            print("Warning: PyYAML not installed, skipping feeds.yml")
        except Exception as e:
            print(f"Warning: Could not load feeds.yml: {e}")
    
    # 3. From OPML file
    if feeds_opml and os.path.exists(feeds_opml):
        try:
            importer = OPMLImporter()
            opml_feeds = importer.import_feeds(feeds_opml)
            feeds.extend(opml_feeds)
        except Exception as e:
            print(f"Warning: Could not load feeds.opml: {e}")
    
    # Remove duplicates while preserving order
    seen = set()
    unique_feeds = []
    for feed in feeds:
        if feed not in seen:
            seen.add(feed)
            unique_feeds.append(feed)
    
    return unique_feeds


def main():
    parser = argparse.ArgumentParser(description='RSS Daily Digest')
    parser.add_argument('--recipient', required=True, help='Email recipient')
    parser.add_argument('--feeds-input', default='', help='Newline-separated feed URLs')
    parser.add_argument('--feeds-yaml', default='feeds.yml', help='Path to feeds.yml file')
    parser.add_argument('--feeds-opml', default='feeds.opml', help='Path to feeds.opml file')
    parser.add_argument('--max-items', type=int, default=50, help='Maximum items per digest')
    parser.add_argument('--lookback-hours', type=int, default=24, help='Hours to look back on first run')
    parser.add_argument('--state-file', default='.state/state.json', help='Path to state file')
    parser.add_argument('--dry-run', action='store_true', help='Generate email but don\'t send')
    
    args = parser.parse_args()
    
    # Load feeds from various sources
    feeds = load_feeds_from_inputs(args.feeds_input, args.feeds_yaml, args.feeds_opml)
    
    if not feeds:
        print("Error: No feeds found. Please provide feeds via --feeds-input, feeds.yml, or feeds.opml")
        sys.exit(1)
    
    print(f"Loaded {len(feeds)} feeds")
    
    # Create state directory if it doesn't exist
    state_path = Path(args.state_file)
    state_path.parent.mkdir(parents=True, exist_ok=True)
    
    # Initialize aggregator
    aggregator = RSSAggregator(
        state_file=args.state_file,
        max_items=args.max_items,
        lookback_hours=args.lookback_hours
    )
    
    # Fetch and process feeds
    print("Fetching and processing feeds...")
    items = aggregator.fetch_and_process(feeds)
    
    if not items:
        print("No new items found")
        return
    
    print(f"Found {len(items)} new items")
    
    # Generate email
    emailer = EmailSender()
    html_content, text_content = emailer.render_email(items)
    
    # Save rendered email for debugging
    state_path.parent.mkdir(parents=True, exist_ok=True)
    with open(state_path.parent / 'last_email.html', 'w', encoding='utf-8') as f:
        f.write(html_content)
    
    if args.dry_run:
        print("Dry run mode - email not sent")
        print(f"HTML email saved to: {state_path.parent / 'last_email.html'}")
        return
    
    # Send email
    try:
        emailer.send_email(args.recipient, html_content, text_content)
        print(f"Email sent successfully to {args.recipient}")
    except Exception as e:
        print(f"Error sending email: {e}")
        sys.exit(1)
    
    # Update state
    aggregator.update_state(items)


if __name__ == '__main__':
    main()
