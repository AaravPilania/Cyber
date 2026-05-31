"""CIBER — launch unified desktop app (default), or alternate modes."""

import os, sys

# Use absolute path to the script/exe location
base_dir = os.path.dirname(os.path.abspath(sys.argv[0]))
os.chdir(base_dir)



import sys





def main():

    if "--cli" in sys.argv:

        from cli import run_cli

        run_cli()

    elif "--ctk" in sys.argv:

        from ui import run

        run()

    elif "--web" in sys.argv:

        from web_launcher import run_web_app

        run_web_app()

    elif "--html" in sys.argv:

        from app import run_app

        run_app()

    elif "--tray" in sys.argv:

        from config import load_config, save_config

        from app import run_app



        cfg = load_config()

        cfg["start_in_tray"] = True

        save_config(cfg)

        run_app()

    else:

        from app import run_app

        run_app()





if __name__ == "__main__":

    try:

        main()

    except KeyboardInterrupt:

        print("\nStopped.")

