"""轨道力学核心：周期、霍曼转移、相位窗口、可见弧段、平面变轨。

所有量可复算；高度取公开值 390 km。
"""
from __future__ import annotations

import math

MU = 398600.4418      # km^3/s^2
R_E = 6371.0          # km
H_STATION = 390.0     # km，公开值
INC_STATION = 41.5    # 度


def sma(h_km: float) -> float:
    """由高度求半长轴。"""
    return R_E + h_km


def period(h_km: float) -> float:
    """轨道周期（分钟）。"""
    a = sma(h_km)
    return 2 * math.pi * math.sqrt(a ** 3 / MU) / 60.0


def speed(h_km: float) -> float:
    """圆轨道速度（km/s）。"""
    return math.sqrt(MU / sma(h_km))


def laps(minutes: float, h_km: float = H_STATION) -> float:
    """把时间换算成圈数。"""
    return minutes / period(h_km)


def hohmann(h1: float, h2: float) -> dict:
    """两圆轨道间的霍曼转移。"""
    r1, r2 = sma(h1), sma(h2)
    at = (r1 + r2) / 2
    t_min = math.pi * math.sqrt(at ** 3 / MU) / 60.0
    dv1 = math.sqrt(MU / r1) * (math.sqrt(2 * r2 / (r1 + r2)) - 1)
    dv2 = math.sqrt(MU / r2) * (1 - math.sqrt(2 * r1 / (r1 + r2)))
    return {"transfer_sma": at, "minutes": t_min,
            "dv1_ms": dv1 * 1000, "dv2_ms": dv2 * 1000,
            "dv_total_ms": (abs(dv1) + abs(dv2)) * 1000}


def lead_angle(t_transfer_min: float, h1: float, h2: float) -> dict:
    """霍曼转移所需的领先角（度）与对应时间窗（分钟）。"""
    t_tg = period(h2)
    tgt = 360.0 * t_transfer_min / t_tg      # 转移期间目标转过
    lead = 180.0 - tgt                        # 点火时目标应领先
    return {"target_deg": tgt, "lead_deg": lead,
            "window_min": abs(lead) / 360.0 * t_tg}


def plane_change_dv(di_deg: float, h_km: float = H_STATION) -> float:
    """平面变轨所需 Δv（m/s）。"""
    v = speed(h_km)
    return 2 * v * math.sin(math.radians(di_deg) / 2) * 1000


def half_arc_deg(elev_deg: float = 5.0, h_km: float = H_STATION) -> float:
    """地面站可见的地心半角（度）。"""
    eps = math.radians(elev_deg)
    lam = math.acos(R_E * math.cos(eps) / sma(h_km)) - eps
    return math.degrees(lam)


def pass_minutes(elev_deg: float = 5.0, h_km: float = H_STATION) -> float:
    """单次过境可见时长（分钟）。"""
    return 2 * half_arc_deg(elev_deg, h_km) / 360.0 * period(h_km)


def catchup_laps(dt_min: float, dphase_deg: float = 180.0,
                 h_km: float = H_STATION) -> float:
    """每圈净追 dt_min 时，追完 dphase_deg 需要的圈数。"""
    T = period(h_km)
    needed_min = dphase_deg / 360.0 * T
    return needed_min / dt_min


def orbit_time(laps_n: int, h_km: float = H_STATION) -> float:
    """n 圈对应的分钟数。"""
    return laps_n * period(h_km)


if __name__ == "__main__":
    T = period(H_STATION)
    print(f"天宫：h={H_STATION} km  T={T:.2f} min  v={speed(H_STATION):.3f} km/s")
    for m, name in ((210, "3.5 小时"), (184.4, "2 圈"), (390, "6.5 小时"), (2880, "2 天")):
        print(f"  {name:8s} {m:7.1f} min = {laps(m):6.2f} 圈")
    h = hohmann(200, H_STATION)
    print(f"\n霍曼 200→390：{h['minutes']:.2f} min，Δv={h['dv_total_ms']:.1f} m/s")
    la = lead_angle(h["minutes"], 200, H_STATION)
    print(f"领先角 {la['lead_deg']:.2f}° → 窗口 {la['window_min']*60:.1f} 秒")
    print(f"平面偏差 1° 代价：{plane_change_dv(1.0):.1f} m/s")
    print(f"单站可见 {pass_minutes():.2f} 分钟/次（仰角 5°）")
    print(f"Φ=1.5 min/圈 追赶 180°：{catchup_laps(1.5):.1f} 圈")
