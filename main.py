
import argparse
import json
import sys

from components.smtp_mailer import EmailSendError, SmtpMailer
from components.tcp_mail_server import TcpMailServer, send_tcp_request
from config.settings import SmtpSettings, TcpSettings


DEFAULT_SUBJECT = "TCP email test"
DEFAULT_BODY = "Hello from the local TCP email test server."


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Run a local TCP server that relays email through SMTP."
    )
    subparsers = parser.add_subparsers(dest="command")

    subparsers.add_parser(
        "config-check",
        help="Check whether required SMTP settings are present.",
    )

    server_parser = subparsers.add_parser(
        "server",
        help="Start the local TCP email server.",
    )
    server_parser.add_argument("--host", help="TCP host to bind.")
    server_parser.add_argument("--port", type=int, help="TCP port to bind.")

    send_parser = subparsers.add_parser(
        "send",
        help="Send a test email through the local TCP server.",
    )
    send_parser.add_argument("--host", help="TCP server host.")
    send_parser.add_argument("--port", type=int, help="TCP server port.")
    send_parser.add_argument("--to", help="Recipient email address.")
    send_parser.add_argument("--subject", default=DEFAULT_SUBJECT, help="Email subject.")
    send_parser.add_argument("--body", default=DEFAULT_BODY, help="Email body text.")

    direct_parser = subparsers.add_parser(
        "direct",
        help="Send a test email directly through SMTP without the TCP server.",
    )
    direct_parser.add_argument("--to", help="Recipient email address.")
    direct_parser.add_argument("--subject", default=DEFAULT_SUBJECT, help="Email subject.")
    direct_parser.add_argument("--body", default=DEFAULT_BODY, help="Email body text.")

    return parser


def print_config_check(settings: SmtpSettings) -> int:
    missing_fields = settings.missing_fields()
    print(f"SMTP host: {settings.host}:{settings.port}")
    print(f"SMTP username: {settings.username or '[missing]'}")
    print(f"SMTP from: {settings.from_email or '[missing]'}")
    print(f"Default recipient: {settings.default_to or '[missing]'}")

    if missing_fields:
        print("Missing required settings:")
        for field_name in missing_fields:
            print(f"- {field_name}")
        return 1

    print("SMTP settings look ready.")
    return 0


def run_server(args: argparse.Namespace, smtp_settings: SmtpSettings) -> int:
    tcp_settings = TcpSettings.from_env()
    host = args.host or tcp_settings.host
    port = args.port or tcp_settings.port

    missing_fields = smtp_settings.missing_fields()
    if missing_fields:
        print("Warning: SMTP settings are incomplete. Send requests will fail until these are set:")
        for field_name in missing_fields:
            print(f"- {field_name}")

    mailer = SmtpMailer(smtp_settings)
    server = TcpMailServer((host, port), mailer=mailer, default_to=smtp_settings.default_to)

    print(f"TCP email server listening on {host}:{port}")
    print("Send one JSON object per line, or use: python main.py send")
    print("Press Ctrl+C to stop.")

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping TCP email server.")
    finally:
        server.server_close()

    return 0


def run_send(args: argparse.Namespace, smtp_settings: SmtpSettings) -> int:
    tcp_settings = TcpSettings.from_env()
    to_email = args.to or smtp_settings.default_to

    if not to_email:
        print("No recipient set. Add DEFAULT_TO to .env or pass --to.")
        return 1

    response = send_tcp_request(
        host=args.host or tcp_settings.host,
        port=args.port or tcp_settings.port,
        payload={
            "to": to_email,
            "subject": args.subject,
            "body": args.body,
        },
    )
    print(json.dumps(response, indent=2))
    return 0 if response.get("ok") else 1


def run_direct(args: argparse.Namespace, smtp_settings: SmtpSettings) -> int:
    to_email = args.to or smtp_settings.default_to
    if not to_email:
        print("No recipient set. Add DEFAULT_TO to .env or pass --to.")
        return 1

    try:
        SmtpMailer(smtp_settings).send_email(
            to_email=to_email,
            subject=args.subject,
            body=args.body,
        )
    except EmailSendError as exc:
        print(exc)
        return 1

    print(f"Email sent to {to_email} through {smtp_settings.host}:{smtp_settings.port}.")
    return 0


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        return 0

    smtp_settings = SmtpSettings.from_env()

    if args.command == "config-check":
        return print_config_check(smtp_settings)
    if args.command == "server":
        return run_server(args, smtp_settings)
    if args.command == "send":
        return run_send(args, smtp_settings)
    if args.command == "direct":
        return run_direct(args, smtp_settings)

    parser.print_help()
    return 1


if __name__ == "__main__":
    sys.exit(main())