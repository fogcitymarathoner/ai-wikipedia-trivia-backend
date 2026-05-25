# https://www.w3resource.com/python-exercises/puzzles/index.php#google_vignette
#
# Lambda
#
funcs = []

for i in range(3):
    """
    lambda i=i: i
    def f(i=i):
        return i
"""
    funcs.append(lambda i=i: i)

for f in funcs:
    print(f())

"""
You are given an n x n 2D matrix representing an image, rotate the image by 90 degrees (clockwise).

You have to rotate the image in-place, which means you have to modify the input 2D matrix directly. DO NOT allocate another 2D matrix and do the rotation.


Input: [[1, 2, 3], [4, 5, 6], [7, 8, 9]]
Output: [[7,4,1],[8,5,2],[9,6,3]]
"""
matrix = [[1, 2, 3], [4, 5, 6], [7, 8, 9]]

def rotate(matrix):
    # in-place change by reference
    n = len(matrix)

    # Step 1: Transpose the matrix
    for i in range(n):
        for j in range(i + 1, n):
            matrix[i][j], matrix[j][i] = matrix[j][i], matrix[i][j]

    # Step 2: Reverse each row
    for i in range(n):
        matrix[i].reverse()
    return matrix

print(rotate(matrix))

matrix = [[1, 2, 3],
          [4, 5, 6],
          [7, 8, 9]]
assert rotate(matrix) == [[7, 4, 1],
                          [8, 5, 2],
                          [9, 6, 3]]
