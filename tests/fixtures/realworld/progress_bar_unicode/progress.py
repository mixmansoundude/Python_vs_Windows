# progress bar i found on a forum, works great in pycharm!!
# prints a bar made of block characters and the percent, on one line
import time
from time import *

def printProgressBar (iteration, total, prefix = '', suffix = '', decimals = 1, length = 40, fill = '█', printEnd = "\r"):
    percent = ("{0:." + str(decimals) + "f}").format(100 * (iteration / float(total)))
    filledLength = int(length * iteration // total)
    bar = fill * filledLength + '-' * (length - filledLength)
    print(f'\r{prefix} |{bar}| {percent}% {suffix}', end = printEnd)
    # Print New Line on Complete
    if iteration == total:
        print()

items = list(range(0, 25))
l = len(items)

printProgressBar(0, l, prefix = 'Progress:', suffix = 'Complete', length = 40)
for i, item in enumerate(items):
    sleep(0.02)
    printProgressBar(i + 1, l, prefix = 'Progress:', suffix = 'Complete', length = 40)

print("all done ✔")
