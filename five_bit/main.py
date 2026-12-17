"""5-BIT - a 2D pixel-art action game in five very different stages.

Run:  python main.py            (title screen)
      python main.py --stage 3  (jump straight to a stage, 1-5)
      python main.py --mute     (no audio)
"""
import argparse

from fivebit.game import Game


def main():
    ap = argparse.ArgumentParser(description="5-BIT")
    ap.add_argument("--stage", type=int, choices=range(1, 6), help="start directly at stage 1-5")
    ap.add_argument("--mute", action="store_true", help="disable audio")
    args = ap.parse_args()
    Game(start_stage=(args.stage - 1) if args.stage else None, mute=args.mute).run()


if __name__ == "__main__":
    main()
