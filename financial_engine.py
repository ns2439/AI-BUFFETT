
def calculate_financials(
    stock_price,
    shares,
    revenue,
    operating_profit,
    net_income,
    equity
):
    if shares <= 0:
        raise ValueError("発行済株式数は0より大きい必要があります")

    if stock_price < 0 or revenue < 0 or operating_profit < 0:
        raise ValueError("株価・売上高・営業利益は0以上にしてください")

    eps = net_income / shares
    per = stock_price / eps if eps > 0 else None

    bps = equity / shares
    pbr = stock_price / bps if bps > 0 else None

    roe = net_income / equity * 100 if equity > 0 else None
    operating_margin = (
        operating_profit / revenue * 100
        if revenue > 0 else None
    )

    return {
        "EPS": eps,
        "PER": per,
        "BPS": bps,
        "PBR": pbr,
        "ROE": roe,
        "営業利益率": operating_margin
    }
