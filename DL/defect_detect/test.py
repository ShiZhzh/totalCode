import torch


def min_plus_multiply(A, B):
    """
    自定义 Min-Plus 矩阵乘法（A ⊗ B）
    :param A: 形状 (n, n) 的距离矩阵
    :param B: 形状 (n, n) 的距离矩阵
    :return: 形状 (n, n) 的乘积矩阵
    """
    n = A.shape[0]
    # 扩展维度以便广播计算：A[i][k] + B[k][j]
    # A: (n, n, 1), B: (1, n, n) → 相加后 (n, n, n)
    A_expand = A.unsqueeze(2)  # (n, n, 1)
    B_expand = B.unsqueeze(0)  # (1, n, n)
    sum_mat = A_expand + B_expand  # (n, n, n)
    # 对k维度取最小值，得到 (n, n)
    result = torch.min(sum_mat, dim=1)[0]
    return result


def min_plus_matrix_power(D, power):
    """
    计算 Min-Plus 矩阵的 power 次幂（D^power）
    :param D: 初始距离矩阵 (n, n)
    :param power: 幂次（正整数）
    :return: D^power 矩阵
    """
    n = D.shape[0]
    # 初始化结果为单位矩阵（Min-Plus 乘法的单位元）
    # 单位矩阵：I[i][j] = 0 if i==j else ∞
    result = torch.full((n, n), float('inf'))
    torch.diagonal(result).fill_(0)  # 对角线置0

    # 快速幂思想（优化循环次数）
    current = D.clone()
    while power > 0:
        if power % 2 == 1:
            result = min_plus_multiply(result, current)
        current = min_plus_multiply(current, current)
        power = power // 2
    return result


def shortest_path_via_matrix_power(adj_matrix,a):
    """
    利用矩阵幂求解任意两点的最短路
    :param adj_matrix: 原始邻接矩阵（n, n），无边用inf，自环用0
    :return: 最短路矩阵 (n, n)
    """
    # 最多需要 n-1 条边，计算 D^(n-1)
    shortest_path_mat = min_plus_matrix_power(adj_matrix, a)
    return shortest_path_mat


# ---------------------- 测试示例 ----------------------
if __name__ == "__main__":
    # 定义图的邻接矩阵（4个节点）
    # 节点：0,1,2,3
    # 边：0→1(2), 0→2(5), 1→2(3), 1→3(7), 2→3(1)
    inf = float('inf')
    adj_matrix = torch.tensor([
        [0,3,8,inf,-4],
        [inf,0,inf,1,7],
        [inf,4,0,inf,inf],
        [2,inf,-5,0,inf],
        [inf,inf,inf,6,0]
    ], dtype=torch.float32)

    # 求解最短路矩阵
    shortest_mat = shortest_path_via_matrix_power(adj_matrix,3)  # 4节点，n-1=3

    print("原始邻接矩阵：")
    print(adj_matrix)
    print("\n任意两点的最短路矩阵：")
    print(shortest_mat)