def fibonacci(n):
    fib_sequence = [0, 1]
    while len(fib_sequence) < n:
        next_value = fib_sequence[-1] + fib_sequence[-2]
        fib_sequence.append(next_value)
    return fib_sequence[:n]

# Calculate the first 10 Fibonacci numbers.
fibonacci_numbers = fibonacci(10)

print("The first 10 Fibonacci numbers are:", fibonacci_numbers)
