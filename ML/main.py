import numpy as np
A = np.array([[-1, 3, -3, 1],
        [3, -6, 3, 0],
        [-3, 3, 0, 0],
        [1, 0, 0, 0]])
A_inv = np.linalg.inv(A)
print(A_inv)
