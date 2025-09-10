# RSS Daily Digest

A GitHub-hosted RSS aggregator that collects multiple RSS/Atom feeds and emails you a single, nicely formatted daily digest. Runs entirely on GitHub Actions with no external server required.

## Features

- 📧 **Daily email digest** at 07:30 Europe/Berlin (configurable)
- 🔄 **Automatic deduplication** across feeds using URL normalization
- 📱 **Mobile-friendly HTML** with plain-text fallback
- ⚙️ **Zero infrastructure** - runs entirely on GitHub Actions
- 🔐 **Secure** - uses GitHub Secrets for email credentials
- 📊 **Smart filtering** - only new items since last run
- 🎨 **Beautiful templates** with feed grouping and modern design

## Quick Setup

### 1. Fork this Repository

Click the "Fork" button to create your own copy of this repository.

### 2. Configure Email Credentials

1. Go to your repository's **Settings** → **Secrets and variables** → **Actions**
2. Add these secrets:
   - `SMTP_USERNAME`: Your Gmail address
   - `SMTP_PASSWORD`: Your Gmail App Password (not your regular password)

#### Getting a Gmail App Password

1. Enable 2-Factor Authentication on your Google account
2. Go to [Google Account Settings](https://myaccount.google.com/)
3. Navigate to **Security** → **2-Step Verification** → **App passwords**
4. Generate a new app password for "Mail"
5. Use this 16-character password as `SMTP_PASSWORD`

### 3. Configure Your Feeds

You have three options to add feeds:

#### Option A: Use the GitHub UI (Recommended)
1. Go to **Actions** → **Daily RSS Digest** → **Run workflow**
2. Enter your email address
3. Paste your feed URLs (one per line)
4. Click **Run workflow**

#### Option B: Edit feeds.yml
Edit the `feeds.yml` file in the repository root:

```yaml
feeds:
  - https://feeds.feedburner.com/oreilly/radar
  - https://blog.codinghorror.com/rss/
  - https://realpython.com/feed/
  # Add more feeds here...
```

#### Option C: Import OPML
1. Export your feeds from your RSS reader as OPML
2. Replace `feeds.opml` with your file
3. The system will automatically import feeds from this file

### 4. Test the Setup

1. Go to **Actions** → **Daily RSS Digest** → **Run workflow**
2. Enter your email and feeds
3. Click **Run workflow**
4. Check your email for the digest!

## Configuration

### Environment Variables

The system uses these environment variables (set automatically in GitHub Actions):

- `SMTP_HOST`: SMTP server (default: smtp.gmail.com)
- `SMTP_PORT`: SMTP port (default: 587)
- `SMTP_USERNAME`: Your email address
- `SMTP_PASSWORD`: Your email password/app password

### Command Line Options

You can run the digest locally with these options:

```bash
python -m digest --help
```

Options:
- `--recipient`: Email recipient (required)
- `--feeds-input`: Newline-separated feed URLs
- `--feeds-yaml`: Path to feeds.yml file (default: feeds.yml)
- `--feeds-opml`: Path to feeds.opml file (default: feeds.opml)
- `--max-items`: Maximum items per digest (default: 50)
- `--lookback-hours`: Hours to look back on first run (default: 24)
- `--state-file`: Path to state file (default: .state/state.json)
- `--dry-run`: Generate email but don't send

### Scheduling

The digest runs daily at 07:30 Europe/Berlin time (05:30 UTC). To change this:

1. Edit `.github/workflows/digest.yml`
2. Modify the cron expression: `cron: '30 5 * * *'`
3. Commit the changes

## How It Works

1. **Fetching**: Downloads RSS/Atom feeds using HTTP with timeouts and retries
2. **Parsing**: Uses `feedparser` to extract items and metadata
3. **Deduplication**: Normalizes URLs and removes tracking parameters
4. **Filtering**: Only includes new items since the last run
5. **Rendering**: Creates beautiful HTML and plain-text emails
6. **Sending**: Delivers via Gmail SMTP
7. **State Management**: Tracks processed items in `.state/state.json`

## State Management

The system maintains state in `.state/state.json`:

```json
{
  "last_run_at": "2024-01-10T05:30:00Z",
  "recent_keys": ["sha256:..."],
  "feeds": {
    "https://example.com/feed": {
      "title": "Example Feed",
      "last_seen_keys": ["sha256:..."],
      "errors": null
    }
  }
}
```

## Troubleshooting

### No emails received
1. Check your spam folder
2. Verify SMTP credentials are correct
3. Check the Actions logs for errors
4. Ensure your Gmail has 2FA enabled and you're using an App Password

### Feeds not updating
1. Check if feed URLs are accessible
2. Look at the Actions logs for feed errors
3. Verify feeds are valid RSS/Atom format

### Manual testing
Run locally to test:
```bash
pip install -r requirements.txt
python -m digest --recipient your@email.com --feeds-input "https://example.com/feed" --dry-run
```

## Customization

### Email Templates
Edit the templates in `digest/templates/`:
- `email.html.j2`: HTML email template
- `email.txt.j2`: Plain text template

### Styling
The HTML template uses modern CSS with:
- Responsive design for mobile
- Clean typography
- Feed grouping
- Error reporting

### Adding Features
The codebase is modular and easy to extend:
- `aggregator.py`: Feed fetching and processing
- `emailer.py`: Email rendering and sending
- `normalize.py`: URL normalization
- `opml_import.py`: OPML file handling

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Test thoroughly
5. Submit a pull request

## License

MIT License - see LICENSE file for details.

## Support

- 📖 [Documentation](https://github.com/your-username/rss-daily-digest)
- 🐛 [Issues](https://github.com/your-username/rss-daily-digest/issues)
- 💬 [Discussions](https://github.com/your-username/rss-daily-digest/discussions)