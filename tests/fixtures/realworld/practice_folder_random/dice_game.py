# week 3 homework: dice game against the computer
import random

rounds = int(input("How many rounds? "))
me = 0
computer = 0

for i in range(rounds):
    a = random.randint(1, 6)
    b = random.randint(1, 6)
    print("You rolled", a, "and the computer rolled", b)
    if a > b:
        me = me + 1
    elif b > a:
        computer = computer + 1

print("Final score: you", me, "computer", computer)
if me > computer:
    print("You win!")
elif computer > me:
    print("The computer wins!")
else:
    print("It is a tie!")
