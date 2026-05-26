# TCP Email Test

This project runs a tiny local TCP server that accepts one JSON email request per line, then relays the message through SMTP. For Gmail, SMTP is the practical free route; sending directly from a local machine or VPS to Gmail's mail servers is much harder because Gmail also checks DNS, reverse DNS, SPF, DKIM, DMARC, port 25 availability, and IP reputation.

## 1. Configure Gmail SMTP

1. Enable 2-Step Verification on the Gmail account you want to send from.
2. Create a Google app password for Mail.
3. Copy `.env.example` to `.env`:

```powershell
Copy-Item .env.example .env
```

4. Edit `.env` and set:

```env
SMTP_USERNAME=your_gmail_address@gmail.com
SMTP_PASSWORD=your_16_character_google_app_password
SMTP_FROM=your_gmail_address@gmail.com
DEFAULT_TO=where_to_send@gmail.com
```

Do not put your normal Gmail password in `.env`; Google blocks that for SMTP in most accounts.

## 2. Check configuration

```powershell
python main.py config-check
```

## 3. Send a direct SMTP test

This verifies Gmail credentials before testing the custom TCP server.

```powershell
python main.py direct
```

You can override the recipient at any time:

```powershell
python main.py direct --to someone@example.com --subject "Hello" --body "Test message"
```

## 4. Run the local TCP email server

Terminal 1:

```powershell
python main.py server
```

Terminal 2:

```powershell
python main.py send --subject "TCP test" --body "Hello from my local TCP server"
```

The TCP request format is newline-delimited JSON:

```json
{"to":"where_to_send@gmail.com","subject":"TCP test","body":"Hello"}
```

## Important VPS note

Keep this test server bound to `127.0.0.1` while learning. If you expose a TCP email endpoint on a VPS, add authentication, TLS, rate limits, logging, firewall rules, and abuse protection before opening it to the internet.

If your future goal is to send mail directly from a VPS without Gmail SMTP, you will need a real SMTP server setup, usually on port 25, plus reverse DNS/PTR, SPF, DKIM, DMARC, and a clean IP reputation. Many VPS providers also block outbound port 25 by default.