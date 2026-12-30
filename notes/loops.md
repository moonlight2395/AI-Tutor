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

## enumerate and zip
Also asked as: enumerate, zip, index and item together, position of each item, loop over two lists at once, pair up lists

`enumerate` gives the position and the item together, so you do not need `range(len(...))`.

```python
for i, fruit in enumerate(["apple", "banana"]):
    print(i, fruit)
```

`zip` walks through two lists side by side. It stops when the shorter one runs out.

```python
for name, score in zip(["Ana", "Ben"], [90, 85]):
    print(name, score)
```

## Looping over a dictionary
Also asked as: dictionary, dict, keys and values, items, count letters

A `for` loop over a dictionary gives its **keys**. Use `.items()` to get the key and the value together.

```python
ages = {"Ana": 12, "Ben": 14}
for name, age in ages.items():
    print(name, age)
```

Adding or removing keys during the loop raises a `RuntimeError`. Changing the value of an existing key is fine.

## Comprehensions
Also asked as: list comprehension, one line loop, build in one line, filter items, square brackets with for inside

A comprehension is a loop that builds a list, written on one line.
Read it as: this value, for each item, if this condition is true.

```python
squares = [n * n for n in range(5) if n != 2]
print(squares)       # [0, 1, 9, 16]
```

It does the same as starting with `[]` and calling `append` inside a `for` loop.
If it needs more than one `for` and one `if`, a normal loop is usually easier to read.

## The else on a loop
Also asked as: for else, while else, else after a loop, else without if, no break

A loop can have an `else`. It runs only when the loop finishes **without** `break`. Read it as "no break".

```python
for n in [3, 5, 7]:
    if n > 10:
        print("found a big one")
        break
else:
    print("no big one")
```

Here no item is above 10, so `break` never runs and the `else` part does. The `else` lines up with `for`, not with `if`.

## Changing a list while looping over it
Also asked as: remove items while looping, delete items in a loop, modify during iteration, skips items, items are skipped

A `for` loop walks a list by position. If you remove an item, the later items shift left and the loop skips one.

```python
nums = [1, 2, 2, 3]
for n in nums:
    if n == 2:
        nums.remove(n)
print(nums)          # [1, 2, 3], one 2 was skipped
```

The safe way is to build a new one with only the items you want to keep: `[n for n in nums if n != 2]`.

## Generators and yield
Also asked as: generator, yield, lazy, one value at a time, iterator, endless sequence

A **generator** is a function with `yield`. Each `yield` hands out one value and pauses the function until the next one is needed.

```python
def countdown(n):
    while n > 0:
        yield n
        n = n - 1
for x in countdown(3):
    print(x)
```

Values are made one at a time, so a generator can describe an endless sequence without filling the memory.
A generator can be used only once. After that it is empty, and looping over it again does nothing.

## How fast a loop is
Also asked as: big O, complexity, speed, slow loop, fast, efficient, performance, number of steps, binary search, halving

To judge a loop, ask how the number of steps grows when the data grows. This is called **big O**.

- One loop over n items takes n steps: O(n). Double the data, double the work.
- A loop over n items inside another one takes n x n steps: O(n²). Double the data, four times the work.
- Halving what is left each time takes very few steps: O(log n). A million items need about 20.

```python
n = 1000
steps = 0
while n > 1:
    n = n // 2
    steps = steps + 1
print(steps)         # 9
```

**Binary search** uses halving. In a sorted list, look at the middle item, then throw away the half that cannot contain the target.

## Alternatives to a loop
Also asked as: loop alternative, instead of a loop, without a loop, without loops, without using a loop, use instead of loops, avoid loops, replace a loop, another way, other ways to repeat, map, filter

Many jobs can be done without a loop of your own. Instead of a loop, you can often use one of these:

- `sum(nums)`, `max(nums)`, `min(nums)` and `len(nums)` replace a loop that adds up, compares or counts.
- `"ha" * 3` repeats text, and `[0] * 3` repeats the items of a list.
- `print(*nums)` prints every item on one line.
- A comprehension, such as `[n * 2 for n in nums]`, builds a new list in one line.
- `map` applies a function to every item, and `filter` keeps only the items you want.

```python
nums = [1, 2, 3]
print(sum(nums))             # 6
print("ha" * 3)              # hahaha
print([n * 2 for n in nums]) # [2, 4, 6]
```

Most of these still go through the items one by one, but Python does it for you. They are shorter to write and easier to read.
Use a normal loop when each turn has several steps, when you need `break`, or when you do not know how many turns you need.
