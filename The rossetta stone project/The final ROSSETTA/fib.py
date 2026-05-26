from c2py.runtime import printf

def fib(n):
    if (n <= 1):
        return n
    return (fib((n - 1)) + fib((n - 2)))
def main():
    printf('%d\n', fib(10))
    return 0

if __name__ == '__main__':
    main()