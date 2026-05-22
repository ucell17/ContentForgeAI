"""ContentForgeAI CLI."""
import argparse, asyncio, json, logging
from .orchestrator import ContentOrchestrator
def main():
    parser = argparse.ArgumentParser(description="ContentForgeAI")
    sub = parser.add_subparsers(dest="cmd")
    c = sub.add_parser("create", help="Create content")
    c.add_argument("--topic", required=True)
    c.add_argument("--type", default="article")
    c.add_argument("--tone", default="professional")
    sub.add_parser("status", help="Show status")
    args = parser.parse_args()
    if args.cmd == "create":
        orch = ContentOrchestrator()
        result = asyncio.run(orch.create_content(args.topic, args.type, args.tone))
        print(json.dumps(result, indent=2))
    elif args.cmd == "status":
        orch = ContentOrchestrator()
        print(json.dumps(orch.get_status(), indent=2))
