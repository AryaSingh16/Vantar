import argparse
import json
from .base import GeneratorConfig
from .synthetic_source import SyntheticSource

def main():
    parser = argparse.ArgumentParser(description="Fusion Bridge Synthetic Event Generator")
    parser.add_argument("--events", type=int, default=50000)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--users", type=int, default=200)
    parser.add_argument("--devices", type=int, default=300)
    parser.add_argument("--accounts", type=int, default=250)
    parser.add_argument("--attack-ratio", type=float, default=0.05)
    parser.add_argument("--output", type=str, help="Output file path")
    parser.add_argument("--format", type=str, choices=["jsonl", "json", "csv"], default="jsonl")
    parser.add_argument("--kafka", action="store_true", help="Publish to Kafka")
    
    args = parser.parse_args()
    
    config = GeneratorConfig(
        seed=args.seed,
        num_events=args.events,
        num_users=args.users,
        num_devices=args.devices,
        num_accounts=args.accounts,
        attack_ratio=args.attack_ratio
    )
    
    source = SyntheticSource()
    events = list(source.generate(config))
    
    if args.output:
        with open(args.output, "w") as f:
            if args.format == "jsonl":
                for event in events:
                    f.write(json.dumps(event) + "\n")
            elif args.format == "json":
                json.dump(events, f, indent=2)
                
    if args.kafka:
        import httpx
        import os
        # Inside Docker use service name; outside use localhost
        api_host = os.environ.get("API_HOST", "localhost")
        api_url = f"http://{api_host}:8000/api/v1/events/ingest"
        print(f"Sending events to {api_url}...")
        with httpx.Client(timeout=10) as client:
            for i, event in enumerate(events):
                try:
                    client.post(api_url, json=event)
                    if i % 100 == 0:
                        print(f"Sent {i}/{len(events)} events")
                except Exception as e:
                    pass
                
    print(f"Generated {len(events)} events.")
    attacks = sum(1 for e in events if e.get("is_attack"))
    print(f"Attack events: {attacks}")

if __name__ == "__main__":
    main()
