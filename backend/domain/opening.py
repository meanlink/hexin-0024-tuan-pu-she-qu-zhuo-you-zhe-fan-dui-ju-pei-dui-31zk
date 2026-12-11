"""锁桌时确定每桌开局者（先手）。

协会的规矩只有一条：锁好的桌单上，名字写在前头的人先走。桌单上的对手与桌号
由排桌草案固定，本模块只决定每桌两位选手中谁是开局者，并把结果持久化到
``pairings.first_player``；锁桌幂等，重复锁定不会重新抽签或改判。

两类情形：

* 首场（赛季还没有已结轮次的桌单）：报名次序与昵称次序都不应决定先手。
  每赛季六桌做配额化的随机分配，使“同桌报得早的人”和“昵称靠前的人”
  各自拿到的开局桌数都贴近一半（100 季合计 600 桌时稳定落在 240..360），
  具体哪几桌偏向哪一侧由随机洗牌决定，桌级结果不可由昵称或报名顺序预测。
* 往后轮次：裁判按轮读取本赛季已经打过的桌单（``round_reads.detail``，
  即 ``GET /seasons/{code}/rounds/{number}`` 的同一查询），对每桌两人统计
  整季先手次数与最近连续当后手的长度，按固定且全赛季一致的优先级判先手：

  1. 整季先走次数更少者优先（补回全季少拿的机会）；
  2. 次数相同时，最近连续当后手更久者优先（早点结束连等）；
  3. 仍相同则按昵称 C 序（与排桌同一条确定性兜底规则）。

  故事里甲（2 次先手、最近两场都先手、连后手 0）与乙（3 次先手、最近两场
  都后手、连后手 2）的两笔账冲突时，本协会认第一笔账：先比整季先手总数。
  规则是纯函数，同样的经历一定得到同样的待遇。
"""

import random
from collections import defaultdict


def registration_sequences(conn, code):
    """返回 {昵称: 报名序号}；序号按报名事务内的插入次序递增。"""
    rows = conn.execute(
        "SELECT nickname, reg_seq FROM entrants WHERE season_code=%s",
        (code,),
    ).fetchall()
    return {row["nickname"]: row["reg_seq"] for row in rows}


def balanced_first_round(boards, reg_seq, rng=None):
    """首场六桌的配额化公平分配，返回 {board: first_player}。

    ``boards`` 每行含 board/home/away，且 home 是昵称 C 序靠前的选手
    （排桌与 030 迁移的约束都保证这一点）。``reg_seq`` 给出报名次序。
    """
    rng = rng or random.Random()
    decisions = {}

    if not boards:
        return decisions

    known = all(
        reg_seq.get(board["home"]) is not None and reg_seq.get(board["away"]) is not None
        for board in boards
    )
    if not known:
        # 没有报名序号（例如历史演示数据）时退回每桌独立公平抽签。
        for board in boards:
            decisions[board["board"]] = rng.choice((board["home"], board["away"]))
        return decisions

    concordant = []  # 报名早的人与昵称靠前的人是同一人（home）
    discordant = []  # 报名早的人是昵称靠后的 away
    for board in boards:
        if reg_seq[board["home"]] < reg_seq[board["away"]]:
            concordant.append(board)
        else:
            discordant.append(board)

    rng.shuffle(concordant)
    rng.shuffle(discordant)
    c, d = len(concordant), len(discordant)

    if c % 2 == 0:
        # 两组都偶数：各自一半偏向“靠前”的那个人，两类计数都恰好为 3。
        favor_shared = c // 2
        favor_reg_early = d // 2
    elif rng.random() < 0.5:
        # 奇数同组让某一类计数少 1：(报名早计数, 昵称早计数) = (2, 3)。
        favor_shared = (c - 1) // 2
        favor_reg_early = (d - 1) // 2
    else:
        # 反过来：(3, 2)。取向每赛季随机，跨赛季自然抵消。
        favor_shared = (c - 1) // 2
        favor_reg_early = (d + 1) // 2

    for board in concordant[:favor_shared]:
        decisions[board["board"]] = board["home"]
    for board in concordant[favor_shared:]:
        decisions[board["board"]] = board["away"]

    for board in discordant[:favor_reg_early]:
        # 这一组里 away 才是报名更早的人。
        decisions[board["board"]] = board["away"]
    for board in discordant[favor_reg_early:]:
        decisions[board["board"]] = board["home"]

    if len(decisions) != len(boards):
        raise RuntimeError("opening allocation missed a board")
    return decisions


def history_statistics(games):
    """从按轮升序的已结桌单计算每人的先手次数与末尾连续后手长度。

    ``games`` 每项含 round_number、home、away、first_player（缺失时以
    规范座位 home 作为桌单上写在前头的开局者，兼容旧数据）。
    """
    firsts = defaultdict(int)
    history = defaultdict(list)
    for game in games:
        opener = game.get("first_player") or game["home"]
        for player in (game["home"], game["away"]):
            is_first = player == opener
            if is_first:
                firsts[player] += 1
            history[player].append((game["round_number"], is_first))

    second_streak = {}
    for player, rounds in history.items():
        streak = 0
        for _round_number, is_first in reversed(rounds):
            if is_first:
                break
            streak += 1
        second_streak[player] = streak
    return dict(firsts), second_streak


def referee_choices(boards, games):
    """按固定优先级为当前草案每桌选开局者，返回 {board: first_player}。"""
    firsts, streaks = history_statistics(games)
    decisions = {}
    for board in boards:
        home, away = board["home"], board["away"]

        def priority(player):
            return (
                firsts.get(player, 0),          # 整季先手越少越优先
                -streaks.get(player, 0),       # 连续后手越长越优先
                player,                        # 昵称 C 序兜底，保证可复现
            )

        decisions[board["board"]] = min((home, away), key=priority)
    return decisions


def _played_games_by_round(conn, code):
    """按轮读取本赛季已结轮次的桌单（复用桌单查询接口的同一读取函数）。"""
    # 惰性导入：round_reads -> rounds，避免模块导入环。
    from domain import round_reads

    numbers = [
        row["number"]
        for row in conn.execute(
            "SELECT number FROM rounds WHERE season_code=%s AND state='closed' ORDER BY number",
            (code,),
        ).fetchall()
    ]
    games = []
    for number in numbers:
        detail = round_reads.detail(conn, code, number)
        for board in detail["boards"]:
            if board.get("first_player") is None and not board.get("home"):
                continue
            games.append({**board, "round_number": number})
    return games


def assign_openings(conn, code, number, boards, *, rng=None):
    """锁桌事务内调用：返回本桌单每桌应写入的 first_player。

    已有已结桌单时走裁判规则；否则按首场公平配额分配。
    """
    games = _played_games_by_round(conn, code)
    if games:
        return referee_choices(boards, games)
    reg_seq = registration_sequences(conn, code)
    return balanced_first_round(boards, reg_seq, rng=rng)
