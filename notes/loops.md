# Python Loops: Beginner Notes

## What a loop is
Also asked as: what is a loop, why use loops, repeat code, do something many times, iteration, indentation, indent

A loop runs the same block of code more than once, so you do not have to copy and paste it.
Each single run of the block is called an **iteration**.
Python has two kinds of loop: `for` and `while`.
The indented lines under the loop line are the **loop body**. Only the body repeats.

```python
for i in range(3):
    print("hello")   # in the body: runs 3 times
print("done")        # not indented: runs once, after the loop
```

## The for loop
Also asked as: for loop syntax, go through a list, loop over a string, each item, loop variable

A `for` loop takes the items of a sequence one at a time.
The **loop variable** holds the current item and changes on every iteration.
The line must end with a colon, and the body must be indented.

```python
for fruit in ["apple", "banana"]:
    print(fruit)
```

This prints `apple`, then `banana`. A `for` loop stops by itself when the items run out.
It works on strings too: `for ch in "cat"` gives `c`, `a`, `t`.

## The range function
Also asked as: range start stop step, count numbers, print numbers 1 to 10, count down backwards, even numbers

`range` produces numbers for a `for` loop. The stop value is **never included**.

- `range(5)` gives 0, 1, 2, 3, 4
- `range(2, 5)` gives 2, 3, 4
- `range(0, 10, 2)` gives 0, 2, 4, 6, 8
- `range(5, 0, -1)` gives 5, 4, 3, 2, 1

The three parts are start, stop and step. Start defaults to 0 and step defaults to 1.
To print 1 to 10, the stop value has to be 11.

## The while loop
Also asked as: while loop syntax, repeat until a condition, loop condition, true or false check

A `while` loop repeats as long as its condition is `True`.
The condition is checked **before** every iteration. If it is `False` at the start, the body never runs.

```python
count = 1
while count <= 3:
    print(count)
    count = count + 1
```

A counting `while` loop needs three parts: a starting value, a condition, and an update that moves towards ending the loop.

## Infinite loops
Also asked as: infinite loop, loop never stops, never ends, runs forever, program stuck, program is frozen, cannot stop my program, prints the same number forever, hangs

An infinite loop is a loop whose condition never becomes `False`.
The most common cause is forgetting the update inside a `while` loop.

```python
count = 1
while count <= 3:
    print(count)     # count never changes, so this prints 1 forever
```

Other causes are an update that moves the wrong way, such as subtracting when you need to add, and an update that is not indented, so it sits outside the body.
Press Ctrl+C in the terminal to stop a program that is stuck.
To find the bug, ask: which variable is in the condition, and does the body change it?

## Off-by-one errors
Also asked as: off by one, one too many, one too few, misses the last number, last number missing, stops early, stops at 9 instead of 10

An off-by-one error means the loop runs one time too many or one time too few.

- `range(1, 10)` stops at 9, because the stop value is not included. Use `range(1, 11)` to reach 10.
- `while count < 5` stops before 5, but `while count <= 5` includes 5.
- A list of 3 items has positions 0, 1 and 2. Asking for position 3 raises an `IndexError`.

To check, write down the first and last value the loop variable takes.

## The break statement
Also asked as: break, exit a loop early, stop a loop when found, leave the loop

`break` ends the loop immediately. Python jumps to the first line after the loop.

```python
for n in [4, 7, 9, 12]:
    if n == 9:
        break
    print(n)
```

This prints 4 and 7. When `n` is 9 the loop ends before `print` runs, so 9 and 12 are not printed.

## The continue statement
Also asked as: continue, skip an item, skip one iteration, ignore a value, difference between break and continue

`continue` skips the rest of the current iteration and moves on to the next one. The loop does not end.

```python
for n in range(1, 6):
    if n == 3:
        continue
    print(n)
```

This prints 1, 2, 4, 5. Compare: `break` leaves the loop, `continue` only skips one turn.
In a `while` loop, a `continue` placed before the update skips the update too, which can cause an infinite loop.

## Nested loops
Also asked as: nested loop, loop inside a loop, inner loop, outer loop, rows and columns, print a grid, star pattern, triangle

A nested loop is a loop inside the body of another loop.
For each **one** iteration of the outer loop, the inner loop runs **all** its iterations.

```python
for row in range(2):
    for col in range(3):
        print(row, col)
```

The body runs 2 x 3 = 6 times. `print("*", end="")` prints without starting a new line, and an empty `print()` starts one.
A `break` in the inner loop ends only the inner loop.

## Adding up values in a loop
Also asked as: sum of numbers, add numbers, running total, accumulator, count how many, total is wrong

To add up values, create a total **before** the loop and update it **inside** the loop.

```python
total = 0
for n in range(1, 4):
    total = total + n
print(total)         # 6
```

A common mistake is putting `total = 0` inside the loop. That resets it every iteration, so only the last value is left.

## Choosing between for and while
Also asked as: for or while, difference between for and while, which loop should I use, when to use while

Use `for` when you know what you are going through: a list, a string, or a fixed number of times.
Use `while` when you do not know how many iterations you need, such as asking for a password until it is correct.
Any counting `for` loop can be written as a `while` loop, but then you must write the start and the update yourself.
