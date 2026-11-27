import math


def calculate_area(radius):
    return math.pi * radius ** 2


def calculate_diameter(radius):
    return radius * 2


class Circle:

    def __init__(self, radius):
        self.radius = radius

    def area(self):
        return calculate_area(self.radius)