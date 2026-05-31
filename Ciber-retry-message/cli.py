"""Terminal mode for CIBER (python main.py --cli)."""

from engine import CiberEngine


def run_cli():
    engine = CiberEngine(on_status=lambda s: print(f"[{s}]"))
    n = engine.refresh_apps()
    print(f"CIBER online — {n} apps found")
    print('Say commands or type them. "exit" to quit.\n')

    while True:
        try:
            user = input("You: ").strip().lower()
        except (EOFError, KeyboardInterrupt):
            print("\nGoodbye")
            break
        if not user:
            continue
        result = engine.process(user)
        print(f"CIBER: {result.message}")
        if result.action == "exit":
            break
        if engine.voice_enabled:
            engine.speak(result.message)
