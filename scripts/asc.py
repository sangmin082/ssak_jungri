#!/usr/bin/env python3
"""App Store Connect API로 배포 준비를 자동화한다.

- 번들 ID가 없으면 등록한다.
- 앱 레코드가 있는지 확인한다(애플이 API로 앱 생성을 막아 두어 이것만은 웹에서 한 번 만들어야 한다).
- 계정 소유자·관리자를 내부 테스터 그룹에 넣는다.
- TestFlight에 올라간 가장 큰 빌드 번호 + 1을 다음 빌드 번호로 정한다.

환경 변수: ASC_KEY_ID, ASC_ISSUER_ID, ASC_KEY_PATH
"""

import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

import jwt

API = "https://api.appstoreconnect.apple.com"


def token():
    with open(os.environ["ASC_KEY_PATH"]) as f:
        key = f.read()
    now = int(time.time())
    # 러너 시계가 애플보다 조금 빠르면 iat가 미래가 되어 401이 난다 — 1분 앞당기고 수명은 15분
    return jwt.encode(
        {"iss": os.environ["ASC_ISSUER_ID"], "iat": now - 60, "exp": now + 900, "aud": "appstoreconnect-v1"},
        key,
        algorithm="ES256",
        headers={"kid": os.environ["ASC_KEY_ID"], "typ": "JWT"},
    )


class ApiError(Exception):
    pass


def call(method, path, params=None, body=None, soft=False):
    url = API + path
    if params:
        url += "?" + urllib.parse.urlencode(params)
    data = json.dumps(body).encode() if body is not None else None
    # 애플 서버가 가끔 5xx를 낸다. 읽기 요청은 몇 번 다시 해 본다
    tries = 5 if method == "GET" else 1
    for attempt in range(tries):
        req = urllib.request.Request(url, data=data, method=method)
        req.add_header("Authorization", "Bearer " + token())
        req.add_header("Content-Type", "application/json")
        try:
            with urllib.request.urlopen(req) as res:
                text = res.read()
                return json.loads(text) if text else {}
        except urllib.error.HTTPError as e:
            detail = e.read().decode(errors="replace")
            if (e.code >= 500 or e.code == 401) and attempt + 1 < tries:
                print(f"App Store Connect API {method} {path} ({e.code}) — 다시 시도합니다")
                time.sleep(15 * (attempt + 1))
                continue
            if soft:
                raise ApiError(f"{method} {path} ({e.code}): {detail}")
            sys.exit(f"::error::App Store Connect API {method} {path} 실패 ({e.code}): {detail}")


def ensure_bundle_id(identifier, name):
    try:
        found = call("GET", "/v1/bundleIds", {"filter[identifier]": identifier, "limit": 200}, soft=True)["data"]
    except ApiError as e:
        # 번들 ID는 한 번 등록하면 그대로다. 조회가 안 되면 이미 있다고 보고 넘어간다
        print(f"::warning::번들 ID 조회 실패(계속합니다): {str(e)[:200]}")
        return
    if any(b["attributes"]["identifier"] == identifier for b in found):
        print(f"번들 ID 있음: {identifier}")
        return
    ascii_name = "".join(ch for ch in name if ch.isascii() and (ch.isalnum() or ch == " ")).strip()
    call("POST", "/v1/bundleIds", body={"data": {"type": "bundleIds", "attributes": {
        "identifier": identifier,
        "name": ascii_name or identifier.split(".")[-1],
        "platform": "IOS",
    }}})
    print(f"번들 ID 등록함: {identifier}")


def find_app(identifier):
    apps = call("GET", "/v1/apps", {"filter[bundleId]": identifier})["data"]
    return next((a for a in apps if a["attributes"]["bundleId"] == identifier), None)


def next_build_number(app_id, minimum):
    builds = call("GET", "/v1/builds", {"filter[app]": app_id, "sort": "-version", "limit": 1})["data"]
    latest = max((int(b["attributes"]["version"]) for b in builds if b["attributes"]["version"].isdigit()), default=0)
    return max(latest + 1, minimum)


def report_builds(app_id):
    """최근 빌드의 처리 상태를 로그에 남긴다 (TestFlight에 언제 뜨는지 확인용)."""
    r = call("GET", "/v1/builds", {"filter[app]": app_id, "sort": "-uploadedDate", "limit": 4,
                                   "include": "buildBetaDetail"}, soft=True)
    if not r:
        return
    detail = {d["id"]: d["attributes"] for d in r.get("included", []) if d["type"] == "buildBetaDetails"}
    for b in r["data"]:
        a = b["attributes"]
        bid = (b.get("relationships", {}).get("buildBetaDetail", {}).get("data") or {}).get("id")
        beta = detail.get(bid, {})
        print(f"빌드 {a.get('version')}: 처리 {a.get('processingState')}, 올린 시각 {a.get('uploadedDate')}, "
              f"내부 테스트 {beta.get('internalBuildState')}, 만료 {a.get('expired')}")


def ensure_app_name(app_id, name):
    """App Store Connect의 앱 이름(한국어)을 Info.plist의 이름과 맞춘다. 실패해도 업로드는 계속한다."""
    try:
        infos = call("GET", f"/v1/apps/{app_id}/appInfos", soft=True)["data"]
        for info in infos:
            locs = call("GET", f"/v1/appInfos/{info['id']}/appInfoLocalizations", {"limit": 50}, soft=True)["data"]
            for loc in locs:
                attrs = loc["attributes"]
                if not (attrs.get("locale") or "").startswith("ko") or attrs.get("name") == name:
                    continue
                call("PATCH", f"/v1/appInfoLocalizations/{loc['id']}", soft=True, body={"data": {
                    "type": "appInfoLocalizations", "id": loc["id"], "attributes": {"name": name},
                }})
                print(f"앱 이름을 바꿨습니다: {attrs.get('name')} → {name}")
    except ApiError as e:
        print(f"::warning::앱 이름 변경 실패(업로드는 계속합니다): {str(e)[:300]}")


def ensure_internal_testers(app_id):
    """계정 소유자·관리자를 내부 테스터 그룹에 넣는다. 그룹은 모든 빌드를 자동으로 받는다.

    로그가 공개되므로 이메일은 찍지 않는다. 실패해도 업로드는 계속한다.
    """
    try:
        groups = call("GET", "/v1/betaGroups",
                      {"filter[app]": app_id, "filter[isInternalGroup]": "true", "limit": 50}, soft=True)["data"]
        if groups:
            group_id = groups[0]["id"]
        else:
            group_id = call("POST", "/v1/betaGroups", soft=True, body={"data": {
                "type": "betaGroups",
                "attributes": {"name": "Internal", "isInternalGroup": True, "hasAccessToAllBuilds": True},
                "relationships": {"app": {"data": {"type": "apps", "id": app_id}}},
            }})["data"]["id"]
            print("내부 테스터 그룹을 만들었습니다")
        users = call("GET", "/v1/users", {"limit": 200}, soft=True)["data"]
        owners = [u["attributes"] for u in users
                  if {"ACCOUNT_HOLDER", "ADMIN"} & set(u["attributes"].get("roles") or [])]
        testers = call("GET", f"/v1/betaGroups/{group_id}/betaTesters", {"limit": 200}, soft=True)["data"]
        present = {(t["attributes"].get("email") or "").lower() for t in testers}
        added = 0
        for user in owners:
            email = user.get("username") or ""
            if not email or email.lower() in present:
                continue
            call("POST", "/v1/betaTesters", soft=True, body={"data": {
                "type": "betaTesters",
                "attributes": {"email": email, "firstName": user.get("firstName") or "",
                               "lastName": user.get("lastName") or ""},
                "relationships": {"betaGroups": {"data": [{"type": "betaGroups", "id": group_id}]}},
            }})
            added += 1
        print(f"내부 테스터: 관리자 {len(owners)}명 중 {added}명을 새로 추가했습니다")
    except ApiError as e:
        print(f"::warning::내부 테스터 추가 실패(업로드는 계속합니다): {str(e)[:300]}")


# 앱의 인앱결제 상품 (SsakJungri/Store/Store.swift와 같아야 한다)
IAP_PRODUCTS = [
    # (id 꼬리, 종류, 가격(원), 한국어 이름, 한국어 설명, 영어 이름, 영어 설명)
    (".removeads", "NON_CONSUMABLE", "3300", "광고 제거", "배너·전면 광고를 없애고 채우기·이어하기·하트를 광고 없이 받습니다.",
     "Remove Ads", "No banner or full-screen ads. Rewards without ads."),
    (".starter", "NON_CONSUMABLE", "2200", "스타터 팩", "광고 제거, 코인 1,000개, 하트 무제한 60분",
     "Starter Pack", "Remove ads, 1,000 coins, 60 min unlimited hearts"),
    (".coins1000", "CONSUMABLE", "1500", "코인 1,000", "게임 코인 1,000개", "1,000 Coins", "1,000 game coins"),
    (".coins4500", "CONSUMABLE", "5500", "코인 4,500", "게임 코인 4,500개", "4,500 Coins", "4,500 game coins"),
    (".coins10000", "CONSUMABLE", "11000", "코인 10,000", "게임 코인 10,000개", "10,000 Coins", "10,000 game coins"),
]


def ensure_iaps(app_id, bundle_id):
    for suffix, kind, krw, ko_name, ko_desc, en_name, en_desc in IAP_PRODUCTS:
        ensure_iap(app_id, bundle_id + suffix, kind, krw, ((("ko", ko_name, ko_desc)), ("en-US", en_name, en_desc)))


def fill_iap_localizations(iap, texts):
    """이미 있는 상품에 빠진 언어 설명만 채운다 (앞선 실행에서 실패한 것)."""
    try:
        have = {l["attributes"].get("locale") for l in call(
            "GET", f"/v2/inAppPurchases/{iap}/inAppPurchaseLocalizations", {"limit": 50}, soft=True)["data"]}
        for locale, name, description in texts:
            if locale in have:
                continue
            call("POST", "/v1/inAppPurchaseLocalizations", soft=True, body={"data": {
                "type": "inAppPurchaseLocalizations",
                "attributes": {"locale": locale, "name": name, "description": description},
                "relationships": {"inAppPurchaseV2": {"data": {"type": "inAppPurchases", "id": iap}}},
            }})
            print(f"인앱결제 설명({locale}) 추가: 완료")
    except ApiError as e:
        print(f"::warning::인앱결제 설명 채우기 실패: {str(e)[:300]}")


def ensure_iap(app_id, product_id, kind, krw, texts):
    """인앱결제 상품이 없으면 만든다: 이름·설명(한/영), 가격, 전 지역 판매.

    심사용 스크린샷은 API로 여기서 올리지 않는다. 실패해도 업로드는 계속한다.
    """
    REMOVE_ADS_KRW = krw
    try:
        found = call("GET", f"/v1/apps/{app_id}/inAppPurchasesV2",
                     {"filter[productId]": product_id, "limit": 10}, soft=True)["data"]
        if found:
            print(f"인앱결제 {product_id}: 이미 있습니다 (상태 {found[0]['attributes'].get('state')})")
            fill_iap_localizations(found[0]["id"], texts)
            return
        iap = call("POST", "/v2/inAppPurchases", soft=True, body={"data": {
            "type": "inAppPurchases",
            "attributes": {"name": texts[0][1], "productId": product_id,
                           "inAppPurchaseType": kind, "familySharable": kind == "NON_CONSUMABLE"},
            "relationships": {"app": {"data": {"type": "apps", "id": app_id}}},
        }})["data"]["id"]
        print(f"인앱결제 {product_id}를 만들었습니다")
    except ApiError as e:
        print(f"::warning::인앱결제 생성 실패(업로드는 계속합니다): {str(e)[:300]}")
        return

    link = {"data": {"type": "inAppPurchases", "id": iap}}
    steps = []
    for locale, name, description in texts:
        steps.append((f"설명({locale})", lambda locale=locale, name=name, description=description: call(
            "POST", "/v1/inAppPurchaseLocalizations", soft=True, body={"data": {
                "type": "inAppPurchaseLocalizations",
                "attributes": {"locale": locale, "name": name, "description": description},
                "relationships": {"inAppPurchaseV2": link},
            }})))

    def price():
        points = call("GET", f"/v2/inAppPurchases/{iap}/pricePoints",
                      {"filter[territory]": "KOR", "limit": 200}, soft=True)["data"]
        match = [p for p in points if float(p["attributes"]["customerPrice"]) == float(REMOVE_ADS_KRW)]
        if not match:
            raise ApiError(f"₩{REMOVE_ADS_KRW} 가격 단계를 찾지 못했습니다")
        call("POST", "/v1/inAppPurchasePriceSchedules", soft=True, body={
            "data": {
                "type": "inAppPurchasePriceSchedules",
                "relationships": {
                    "inAppPurchase": link,
                    "baseTerritory": {"data": {"type": "territories", "id": "KOR"}},
                    "manualPrices": {"data": [{"type": "inAppPurchasePrices", "id": "${price}"}]},
                },
            },
            "included": [{
                "type": "inAppPurchasePrices", "id": "${price}",
                "attributes": {"startDate": None},
                "relationships": {
                    "inAppPurchaseV2": link,
                    "inAppPurchasePricePoint": {"data": {"type": "inAppPurchasePricePoints", "id": match[0]["id"]}},
                },
            }],
        })

    def availability():
        territories = call("GET", "/v1/territories", {"limit": 200}, soft=True)["data"]
        call("POST", "/v1/inAppPurchaseAvailabilities", soft=True, body={"data": {
            "type": "inAppPurchaseAvailabilities",
            "attributes": {"availableInNewTerritories": True},
            "relationships": {
                "inAppPurchase": link,
                "availableTerritories": {"data": [{"type": "territories", "id": t["id"]} for t in territories]},
            },
        }})

    steps += [(f"가격 ₩{REMOVE_ADS_KRW}", price), ("판매 지역", availability)]
    for label, step in steps:
        try:
            step()
            print(f"인앱결제 {label}: 완료")
        except ApiError as e:
            print(f"::warning::인앱결제 {label} 실패(업로드는 계속합니다): {str(e)[:300]}")


def summary(text):
    path = os.environ.get("GITHUB_STEP_SUMMARY")
    if path:
        with open(path, "a") as f:
            f.write(text + "\n")
    print(text)


def output(name, value):
    path = os.environ.get("GITHUB_OUTPUT")
    if path:
        with open(path, "a") as f:
            f.write(f"{name}={value}\n")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--bundle-id", required=True)
    parser.add_argument("--name", required=True)
    parser.add_argument("--min-build", type=int, default=1)
    args = parser.parse_args()

    ensure_bundle_id(args.bundle_id, args.name)

    app = find_app(args.bundle_id)
    if app is None:
        summary(
            "## App Store Connect에 앱을 한 번 만들어 주세요\n\n"
            "애플이 API로 앱 생성을 허용하지 않아 이 단계만 웹에서 해야 합니다(약 1분).\n\n"
            "1. https://appstoreconnect.apple.com/apps 에서 **+ → 신규 앱**\n"
            "2. 아래 값을 그대로 입력\n\n"
            f"| 항목 | 값 |\n|---|---|\n| 플랫폼 | iOS |\n| 이름 | {args.name} |\n"
            f"| 기본 언어 | 한국어 |\n| 번들 ID | {args.bundle_id} |\n| SKU | {args.bundle_id} |\n"
            "| 사용자 액세스 | 전체 액세스 |\n\n"
            "3. 이 워크플로를 다시 실행하세요."
        )
        sys.exit(f"::error::App Store Connect에 {args.bundle_id} 앱이 없습니다. 실행 요약(Summary)의 안내를 따라 주세요.")

    ensure_app_name(app["id"], args.name)
    ensure_internal_testers(app["id"])
    ensure_iaps(app["id"], args.bundle_id)

    report_builds(app["id"])
    build = next_build_number(app["id"], args.min_build)
    print(f"앱 ID {app['id']}, 다음 빌드 번호 {build}")
    output("app_id", app["id"])
    output("build_number", build)


if __name__ == "__main__":
    main()
