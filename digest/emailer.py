"""
Email sending functionality using Gmail SMTP
"""
import os
import smtplib
from datetime import datetime
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from pathlib import Path
from typing import List, Dict, Any

from jinja2 import Environment, FileSystemLoader

from .aggregator import FeedItem


class EmailSender:
    """Handles email rendering and sending via Gmail SMTP"""
    
    def __init__(self):
        self.smtp_host = os.getenv('SMTP_HOST', 'smtp.gmail.com')
        self.smtp_port = int(os.getenv('SMTP_PORT', '587'))
        self.smtp_username = os.getenv('SMTP_USERNAME')
        self.smtp_password = os.getenv('SMTP_PASSWORD')
        
        # Setup Jinja2 environment
        template_dir = Path(__file__).parent / 'templates'
        self.jinja_env = Environment(
            loader=FileSystemLoader(template_dir),
            autoescape=True
        )
    
    def _group_items_by_feed(self, items: List[FeedItem]) -> Dict[str, List[FeedItem]]:
        """Group items by feed title"""
        grouped = {}
        for item in items:
            if item.feed_title not in grouped:
                grouped[item.feed_title] = []
            grouped[item.feed_title].append(item)
        return grouped
    
    def _get_errors_from_state(self, state_file: str = '.state/state.json') -> List[str]:
        """Extract feed errors from state file"""
        errors = []
        try:
            import json
            with open(state_file, 'r', encoding='utf-8') as f:
                state = json.load(f)
                for feed_url, feed_data in state.get('feeds', {}).items():
                    if feed_data.get('errors'):
                        errors.append(f"{feed_data.get('title', 'Unknown')}: {feed_data['errors']}")
        except:
            pass
        return errors
    
    def render_email(self, items: List[FeedItem], state_file: str = '.state/state.json') -> tuple[str, str]:
        """Render HTML and text versions of the email"""
        if not items:
            return "", ""
        
        # Group items by feed
        items_by_feed = self._group_items_by_feed(items)
        
        # Get current date in Europe/Berlin timezone
        try:
            import pytz
            berlin_tz = pytz.timezone('Europe/Berlin')
            now = datetime.now(berlin_tz)
            date_local = now.strftime('%A, %B %d, %Y')
        except ImportError:
            # Fallback if pytz not available
            now = datetime.now()
            date_local = now.strftime('%A, %B %d, %Y')
        
        # Get feed errors
        errors = self._get_errors_from_state(state_file)
        
        # Template context
        context = {
            'items': items,
            'items_by_feed': items_by_feed,
            'date_local': date_local,
            'errors': errors
        }
        
        # Render HTML template
        html_template = self.jinja_env.get_template('email.html.j2')
        html_content = html_template.render(**context)
        
        # Render text template
        text_template = self.jinja_env.get_template('email.txt.j2')
        text_content = text_template.render(**context)
        
        return html_content, text_content
    
    def send_email(self, recipient: str, html_content: str, text_content: str) -> None:
        """Send email via Gmail SMTP"""
        if not self.smtp_username or not self.smtp_password:
            raise ValueError("SMTP credentials not configured. Set SMTP_USERNAME and SMTP_PASSWORD environment variables.")
        
        # Create message
        msg = MIMEMultipart('alternative')
        msg['From'] = self.smtp_username
        msg['To'] = recipient
        
        # Get current date for subject
        try:
            import pytz
            berlin_tz = pytz.timezone('Europe/Berlin')
            now = datetime.now(berlin_tz)
            date_str = now.strftime('%Y-%m-%d')
        except ImportError:
            now = datetime.now()
            date_str = now.strftime('%Y-%m-%d')
        
        # Count items from HTML content (rough estimate)
        item_count = html_content.count('<div class="item">')
        msg['Subject'] = f"Your RSS Daily • {date_str} • {item_count} items"
        
        # Add text and HTML parts
        text_part = MIMEText(text_content, 'plain', 'utf-8')
        html_part = MIMEText(html_content, 'html', 'utf-8')
        
        msg.attach(text_part)
        msg.attach(html_part)
        
        # Send email
        try:
            with smtplib.SMTP(self.smtp_host, self.smtp_port) as server:
                server.starttls()
                server.login(self.smtp_username, self.smtp_password)
                server.send_message(msg)
        except Exception as e:
            raise Exception(f"Failed to send email: {e}")
    
    def send_test_email(self, recipient: str) -> None:
        """Send a test email with sample content"""
        # Create sample items
        sample_items = [
            FeedItem(
                title="Sample RSS Item 1",
                link="https://example.com/item1",
                description="This is a sample description for the first item.",
                published_at=datetime.now(),
                feed_title="Sample Feed 1",
                feed_url="https://example.com/feed1",
                dedup_key="sample1"
            ),
            FeedItem(
                title="Sample RSS Item 2",
                link="https://example.com/item2",
                description="This is a sample description for the second item.",
                published_at=datetime.now(),
                feed_title="Sample Feed 2",
                feed_url="https://example.com/feed2",
                dedup_key="sample2"
            )
        ]
        
        html_content, text_content = self.render_email(sample_items)
        self.send_email(recipient, html_content, text_content)
