"""隧道火灾：临界风速、逆流长度、烟前锋、ASET。

降阶模型 —— 用于讲趋势，不用于事故重建。
"""
from __future__ import annotations

import math

G = 9.81
RHO = 1.2          # kg/m3
CP = 1000.0        # J/(kg·K)
T_INF = 293.0      # K
T_F = 1000.0       # K，火区烟气温度量级


def Q_star(Q_w: float, H: float) -> float:
    """无量纲热释放率。"""
    return Q_w / (RHO * CP * T_INF * math.sqrt(G) * H ** 2.5)


def fr(V: float, H: float) -> float:
    """Froude 数。"""
    return V / math.sqrt(G * H)


def backlayering(V: float, Q_w: float, H: float) -> float:
    """逆流长度（m）。V 为纵向通风速度。

    Li–Ingason 形式：L_b/H = 18.5 ln(0.81 Q*^(1/3)/Fr)
    当 0.81 Q*^(1/3)/Fr <= 1 时视为无逆流。
    """
    if V <= 0:
        return float("inf")
    qs = Q_star(Q_w, H) ** (1 / 3)
    f = fr(V, H)
    ratio = 0.81 * qs / f
    if ratio <= 1.0:
        return 0.0
    return 18.5 * math.log(ratio) * H


def critical_velocity(Q_w: float, H: float) -> float:
    """临界风速：逆流长度归零对应的 V。"""
    qs = Q_star(Q_w, H) ** (1 / 3)
    fr_c = 0.81 * qs
    return fr_c * math.sqrt(G * H)


def kennedy_velocity(Q_w: float, H: float, A: float, kg: float = 0.606) -> float:
    """Kennedy 式临界风速（对照用）。"""
    return kg * (G * H * Q_w / (RHO * CP * A * T_F)) ** (1 / 3)


# ------------------------------------------------------------------ 烟前锋
def front_speed(V: float, Q_w: float, H: float) -> float:
    """顺风方向烟前锋速度（m/s）。通风 + 浮力驱动。"""
    buoy = 0.35 * (Q_w / 1e6) ** (1 / 3)
    return V + buoy


def arrival_times(V: float, Q_w: float, H: float,
                  x_list, x0: float = 0.0) -> dict:
    """烟前锋到达各位置的时间（s）。x0 为起火点。"""
    vf = front_speed(V, Q_w, H)
    return {float(x): abs(float(x) - x0) / vf for x in x_list}


# ------------------------------------------------------------------ 能见度/毒性
def vis_drop_time(distance: float, V: float, Q_w: float) -> float:
    """烟到达后，能见度降到 10 m 所需的额外时间（s）。

    简化：烟层以约 0.1 m/s 下沉，能见度随烟层厚度近似线性下降。
    """
    h_clear0 = 3.0            # 初始清晰层高度（m）
    need = 2.0                # 降到不足 2 m 清晰层即视为能见度不足
    rate = 0.05 + 0.02 * (Q_w / 1e6) ** 0.5
    return max(0.0, (h_clear0 - need) / rate)


def walk_time(distance: float, speed: float = 1.2) -> float:
    """步行时间（s）。默认 1.2 m/s（成年人快走，含烟中减速）。"""
    return distance / speed


def co_incap_time(ppm: float) -> float:
    """CO 失能时间的量级（分钟）。FED 近似。"""
    if ppm <= 0:
        return float("inf")
    # FED = 1 判据：t = 5400 / ppm^0.86 (min) 量级
    return 5400.0 / ppm ** 0.86


if __name__ == "__main__":
    H = 6.0
    A = 60.0
    fires = [("小汽车", 5e6), ("大巴", 25e6), ("货车(塑料)", 50e6)]
    print(f"隧道断面 H={H} m, A={A} m2")
    print("火源          Q*      临界风速(Li)  Kennedy   顺风前锋速度")
    for name, Q in fires:
        qs = Q_star(Q, H)
        vc = critical_velocity(Q, H)
        vk = kennedy_velocity(Q, H, A)
        vf = front_speed(vc, Q, H)
        print(f"{name:10s} {qs:7.3f}   {vc:8.2f} m/s  {vk:7.2f}   {vf:8.2f} m/s")

    print("\n逆流长度（50 MW，H=6 m）")
    Q = 50e6
    for V in (0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 4.0, 5.0):
        print(f"  V={V:4.1f} m/s → L_b = {backlayering(V, Q, H):7.1f} m")

    print("\nCO 失能时间（分钟）")
    for ppm in (200, 500, 1000, 2000, 4000):
        print(f"  {ppm:5d} ppm → {co_incap_time(ppm):6.1f} min")

    print("\n烟前锋到达时间（50 MW，V=2 m/s）")
    vf = front_speed(2.0, 50e6, H)
    for d in (100, 300, 600, 1000, 1500, 2400):
        print(f"  {d:5d} m → {d/vf/60:6.1f} min")
