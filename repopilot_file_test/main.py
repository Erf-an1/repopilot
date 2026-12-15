def greet():
    from folder1.folder2.method4 import devide
    from folder1.method3 import sub
    from method1 import add
    from method2 import mult

    print("Hello")
    options = ["add", "subtract", "multiply", "devide"]
    for i, option in enumerate(options):
        print(f"{i+1}. {option}")

    # Ask user for input
    num1 = float(input("Enter the first number: "))
    num2 = float(input("Enter the second number: "))
    choice = int(input("Select an operation (1-4): ")) - 1

    if choice == 0:
        result = add(num1, num2)
    elif choice == 1:
        result = sub(num1, num2)
    elif choice == 2:
        result = mult(num1, num2)
    else:
        result = devide(num1, num2)

    print(f"The result is: {result}")
greet()
