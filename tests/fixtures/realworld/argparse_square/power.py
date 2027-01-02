import argparse

parser = argparse.ArgumentParser(description="Raise a number to a power.")
parser.add_argument("number", type=int, help="the number to start from")
parser.add_argument("-p", "--power", type=int, default=2, help="the power (default 2)")
parser.add_argument("-v", "--verbose", action="store_true", help="say what was worked out")
args = parser.parse_args()

answer = args.number ** args.power
if args.verbose:
    print(f"{args.number} to the power of {args.power} is {answer}")
else:
    print(answer)
