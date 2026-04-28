import numpy as np

# 定义棋盘大小
BOARD_SIZE = 15

# 定义一个二维数组表示棋盘
board = np.zeros((BOARD_SIZE, BOARD_SIZE), dtype=int)

# 定义方向数组 (上下左右及四个对角线方向)
DIRECTIONS = [(0, 1), (1, 0), (1, 1), (1, -1)]

# 动态规划表
dp = {}


def print_board():
    """打印棋盘"""
    print("  " + " ".join([f"{i:2}" for i in range(BOARD_SIZE)]))
    for i in range(BOARD_SIZE):
        row = ""
        for j in range(BOARD_SIZE):
            if board[i][j] == 1:
                row += " X "
            elif board[i][j] == 2:
                row += " O "
            else:
                row += " . "
        print(f"{i:2}" + row)


def is_winner(x, y, player):
    """检查当前位置是否形成五子连珠"""
    for dx, dy in DIRECTIONS:
        count = 1
        # 正向计数
        nx, ny = x + dx, y + dy
        while 0 <= nx < BOARD_SIZE and 0 <= ny < BOARD_SIZE and board[nx][ny] == player:
            count += 1
            nx += dx
            ny += dy
        # 反向计数
        nx, ny = x - dx, y - dy
        while 0 <= nx < BOARD_SIZE and 0 <= ny < BOARD_SIZE and board[nx][ny] == player:
            count += 1
            nx -= dx
            ny -= dy
        # 如果达到五子连珠，返回 True
        if count >= 5:
            return True
    return False


def dp_solve(state, player):
    """
    动态规划求解当前状态
    :param state: 当前棋盘状态 (元组表示)
    :param player: 当前下棋的玩家 (1 表示玩家, 2 表示 AI)
    :return: True 表示当前玩家必胜，False 表示当前玩家不一定胜
    """
    if state in dp:
        return dp[state]

    # 检查是否是终局状态
    for x in range(BOARD_SIZE):
        for y in range(BOARD_SIZE):
            if board[x][y] != 0 and is_winner(x, y, board[x][y]):
                dp[state] = (board[x][y] == player)  # 如果当前玩家获胜，返回 True
                return dp[state]

    # 模拟所有可能的下一步
    for x in range(BOARD_SIZE):
        for y in range(BOARD_SIZE):
            if board[x][y] == 0:
                # 假设在 (x, y) 下棋
                board[x][y] = player
                next_state = tuple(tuple(row) for row in board)
                opponent = 1 if player == 2 else 2  # 切换到对手
                if not dp_solve(next_state, opponent):  # 如果对手无论如何都无法获胜
                    board[x][y] = 0  # 回溯
                    dp[state] = True
                    return True
                board[x][y] = 0  # 回溯

    dp[state] = False  # 如果没有任何一步能让当前玩家获胜
    return False


def ai_move():
    """AI下棋 (使用动态规划保证先手必胜策略)"""
    global x, y
    best_move = None
    initial_state = tuple(tuple(row) for row in board)

    for x in range(BOARD_SIZE):
        for y in range(BOARD_SIZE):
            if board[x][y] == 0:
                # 假设在 (x, y) 下棋
                board[x][y] = 2
                next_state = tuple(tuple(row) for row in board)
                if not dp_solve(next_state, 1):  # 如果对手无论如何都无法获胜
                    best_move = (x, y)
                    board[x][y] = 0
                    break
                board[x][y] = 0

    if best_move:
        x, y = best_move
    else:
        # 如果没有找到必胜策略，随机选择一个空位
        for x in range(BOARD_SIZE):
            for y in range(BOARD_SIZE):
                if board[x][y] == 0:
                    break
            else:
                continue
            break
    board[x][y] = 2
    return x, y


def human_move():
    """人类玩家下棋"""
    while True:
        try:
            x, y = map(int, input("请输入你的下棋位置 (x y): ").split())
            if 0 <= x < BOARD_SIZE and 0 <= y < BOARD_SIZE and board[x][y] == 0:
                board[x][y] = 1
                return x, y
            else:
                print("无效位置，请重新输入")
        except ValueError:
            print("输入格式错误，请输入两个数字 (x y)")


def main():
    print("欢迎来到人机五子棋！")
    print_board()
    while True:
        # 人类玩家下棋
        print("轮到你了 (X)：")
        x, y = human_move()
        print_board()
        if is_winner(x, y, 1):
            print("恭喜你获胜了！")
            break

        # AI下棋
        print("轮到AI了 (O)：")
        x, y = ai_move()
        print(f"AI下棋位置: {x} {y}")
        print_board()
        if is_winner(x, y, 2):
            print("AI获胜！")
            break


if __name__ == "__main__":
    main()