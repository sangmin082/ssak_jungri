#!/usr/bin/env python3
"""App Store 심사 제출 준비: 스토어 문구, 분류, 연령 등급, 가격, 스크린샷, 빌드 연결, 제출.

docs/store/ko.json의 문구와 docs/store/screens/*.png(6.9인치), docs/store/iap_review.png를 올린다.
docs/store/SUBMIT 파일이 있으면 준비가 끝난 뒤 심사에 제출한다(출시는 수동: 승인 후 직접 출시).
API로 못 하는 일(앱 개인정보 답변, 심사 연락처)은 실행 요약에 할 일로 남긴다.

환경 변수: ASC_KEY_ID, ASC_ISSUER_ID, ASC_KEY_PATH
"""

import glob
import hashlib
import json
import os
import sys
import urllib.request

sys.path.insert(0, os.path.dirname(__file__))
from asc import ApiError, call, find_app, summary  # noqa: E402

ROOT = os.path.join(os.path.dirname(__file__), "..")
STORE = os.path.join(ROOT, "docs", "store")
VERSION = "1.0.0"
COPYRIGHT = "2026 Lipsy Studio"
todo = []
problems = []


def soft(label, fn):
    try:
        r = fn()
        print(f"{label}: 완료")
        return r
    except ApiError as e:
        problems.append(f"{label}: {str(e)[:400]}")
        print(f"::warning::{label} 실패: {str(e)[:600]}")
        return None


def patch(kind, ident, attrs=None, rels=None):
    data = {"type": kind, "id": ident}
    if attrs:
        data["attributes"] = attrs
    if rels:
        data["relationships"] = rels
    return call("PATCH", f"/v1/{kind}/{ident}", body={"data": data}, soft=True)


def patch_dropping_unknown(kind, ident, attrs):
    """모르는 속성이 있으면 그 속성을 빼고 다시 보낸다 (연령 등급 문항이 해마다 바뀜)."""
    attrs = dict(attrs)
    for _ in range(len(attrs) + 10):
        try:
            return patch(kind, ident, attrs)
        except ApiError as e:
            text = str(e)
            if "ATTRIBUTE.REQUIRED" in text:
                # 새로 생긴 필수 문항: 기본은 '없음'(false), 등급형이면 NONE으로 다시
                import re
                need = re.findall(r"attribute '(\w+)'", text)
                if need and need[0] not in attrs:
                    attrs[need[0]] = False
                    print(f"  필수 항목 추가: {need[0]}=false")
                    continue
                if need and attrs.get(need[0]) is False:
                    attrs[need[0]] = "NONE"
                    print(f"  필수 항목 다시: {need[0]}=NONE")
                    continue
            import re
            ptr = re.findall(r"/data/attributes/(\w+)", text)
            if ptr and ptr[0] in attrs and attrs[ptr[0]] is False and "ATTRIBUTE.REQUIRED" not in text:
                attrs[ptr[0]] = "NONE"
                print(f"  형식 바꿔 다시: {ptr[0]}=NONE")
                continue
            bad = [k for k in attrs if f"'{k}'" in text or f"/{k}" in text or f'"{k}"' in text]
            if not bad:
                raise
            for k in bad:
                attrs.pop(k)
            print(f"  모르는 항목을 빼고 다시: {bad}")
    raise ApiError("남은 항목이 없음")


def upload(kind, rel_name, rel_type, rel_id, path):
    """스크린샷 예약 → 조각 업로드 → 완료 표시."""
    blob = open(path, "rb").read()
    res = call("POST", f"/v1/{kind}", soft=True, body={"data": {
        "type": kind,
        "attributes": {"fileName": os.path.basename(path), "fileSize": len(blob)},
        "relationships": {rel_name: {"data": {"type": rel_type, "id": rel_id}}},
    }})["data"]
    for op in res["attributes"]["uploadOperations"]:
        part = blob[op["offset"]: op["offset"] + op["length"]]
        req = urllib.request.Request(op["url"], data=part, method=op["method"])
        for h in op.get("requestHeaders", []):
            req.add_header(h["name"], h["value"])
        urllib.request.urlopen(req).read()
    patch(kind, res["id"], {"uploaded": True, "sourceFileChecksum": hashlib.md5(blob).hexdigest()})
    return res["id"]


def app_level(app_id):
    soft("콘텐츠 권한(제3자 콘텐츠 없음)", lambda: patch("apps", app_id, {
        "contentRightsDeclaration": "DOES_NOT_USE_THIRD_PARTY_CONTENT"}))


def app_info(app_id, meta):
    infos = call("GET", f"/v1/apps/{app_id}/appInfos")["data"]
    editable = [i for i in infos if i["attributes"].get("appStoreState") not in ("READY_FOR_SALE", "REPLACED_WITH_NEW_INFO")]
    info = (editable or infos)[0]
    cat = lambda c: {"data": {"type": "appCategories", "id": c}}  # noqa: E731
    soft("카테고리(게임 › 퍼즐, 캐주얼)", lambda: patch("appInfos", info["id"], rels={
        "primaryCategory": cat("GAMES"),
        "primarySubcategoryOne": cat("GAMES_PUZZLE"),
        "primarySubcategoryTwo": cat("GAMES_CASUAL"),
    }))
    locs = call("GET", f"/v1/appInfos/{info['id']}/appInfoLocalizations", {"limit": 50})["data"]
    ko = next((l for l in locs if l["attributes"]["locale"].startswith("ko")), None)
    if ko:
        soft("부제·개인정보 처리방침 URL", lambda: patch("appInfoLocalizations", ko["id"], {
            "subtitle": meta["subtitle"], "privacyPolicyUrl": meta["privacyPolicyUrl"]}))

    def age():
        decl = call("GET", f"/v1/appInfos/{info['id']}/ageRatingDeclaration", soft=True)["data"]
        none = "NONE"
        attrs = {
            "alcoholTobaccoOrDrugUseOrReferences": none, "contests": none, "gamblingSimulated": none,
            "horrorOrFearThemes": none, "matureOrSuggestiveThemes": none, "medicalOrTreatmentInformation": none,
            "profanityOrCrudeHumor": none, "sexualContentGraphicAndNudity": none, "sexualContentOrNudity": none,
            "violenceCartoonOrFantasy": none, "violenceRealistic": none,
            "violenceRealisticProlongedGraphicOrSadistic": none, "gunsOrOtherWeapons": none,
            "gambling": False, "unrestrictedWebAccess": False, "lootBox": False, "messagingAndChat": False,
            "userGeneratedContent": False, "advertising": True, "ageAssurance": False,
            "parentalControls": False, "healthOrWellnessTopics": False,
        }
        return patch_dropping_unknown("ageRatingDeclarations", decl["id"], attrs)
    soft("연령 등급(4+, 광고 있음)", age)


def pricing(app_id):
    def price():
        try:
            call("GET", f"/v1/apps/{app_id}/appPriceSchedule", soft=True)
            existing = call("GET", f"/v1/apps/{app_id}/appPriceSchedule/manualPrices", {"limit": 5}, soft=True)["data"]
            if existing:
                print("  가격이 이미 정해져 있습니다")
                return
        except ApiError:
            pass
        points = call("GET", f"/v1/apps/{app_id}/appPricePoints", {"filter[territory]": "KOR", "limit": 200}, soft=True)["data"]
        free = next(p for p in points if float(p["attributes"]["customerPrice"]) == 0)
        call("POST", "/v1/appPriceSchedules", soft=True, body={
            "data": {"type": "appPriceSchedules", "relationships": {
                "app": {"data": {"type": "apps", "id": app_id}},
                "baseTerritory": {"data": {"type": "territories", "id": "KOR"}},
                "manualPrices": {"data": [{"type": "appPrices", "id": "${free}"}]}}},
            "included": [{"type": "appPrices", "id": "${free}", "attributes": {"startDate": None},
                          "relationships": {"appPricePoint": {"data": {"type": "appPricePoints", "id": free["id"]}}}}],
        })
    soft("가격(무료)", price)

    def availability():
        try:
            call("GET", f"/v1/apps/{app_id}/appAvailabilityV2", soft=True)
            print("  판매 지역이 이미 정해져 있습니다")
            return
        except ApiError:
            pass
        terr = call("GET", "/v1/territories", {"limit": 200}, soft=True)["data"]
        ids = [t["id"] for t in terr]
        call("POST", "/v2/appAvailabilities", soft=True, body={
            "data": {"type": "appAvailabilities", "attributes": {"availableInNewTerritories": True},
                     "relationships": {"app": {"data": {"type": "apps", "id": app_id}},
                                       "territoryAvailabilities": {"data": [
                                           {"type": "territoryAvailabilities", "id": f"${{{t}}}"} for t in ids]}}},
            "included": [{"type": "territoryAvailabilities", "id": f"${{{t}}}", "attributes": {"available": True},
                          "relationships": {"territory": {"data": {"type": "territories", "id": t}}}} for t in ids],
        })
    soft("판매 지역(전체)", availability)


def version(app_id, meta):
    vs = call("GET", f"/v1/apps/{app_id}/appStoreVersions", {"filter[platform]": "IOS", "limit": 10})["data"]
    open_states = ("PREPARE_FOR_SUBMISSION", "DEVELOPER_REJECTED", "REJECTED", "METADATA_REJECTED", "INVALID_BINARY")
    v = next((x for x in vs if x["attributes"]["appStoreState"] in open_states), None)
    if v is None:
        states = [(x["attributes"]["versionString"], x["attributes"]["appStoreState"]) for x in vs]
        if not vs:
            v = call("POST", "/v1/appStoreVersions", body={"data": {
                "type": "appStoreVersions", "attributes": {"platform": "IOS", "versionString": VERSION},
                "relationships": {"app": {"data": {"type": "apps", "id": app_id}}}}})["data"]
        else:
            print(f"고칠 수 있는 버전이 없습니다: {states}")
            return None
    vid = v["id"]
    print(f"버전 {v['attributes']['versionString']} ({v['attributes']['appStoreState']})")
    soft("버전 정보(1.0.0, 저작권, 수동 출시)", lambda: patch("appStoreVersions", vid, {
        "versionString": VERSION, "copyright": COPYRIGHT, "releaseType": "MANUAL"}))

    locs = call("GET", f"/v1/appStoreVersions/{vid}/appStoreVersionLocalizations", {"limit": 50})["data"]
    ko = next((l for l in locs if l["attributes"]["locale"].startswith("ko")), None)
    if ko is None:
        ko = soft("한국어 설명 만들기", lambda: call("POST", "/v1/appStoreVersionLocalizations", soft=True, body={"data": {
            "type": "appStoreVersionLocalizations", "attributes": {"locale": "ko"},
            "relationships": {"appStoreVersion": {"data": {"type": "appStoreVersions", "id": vid}}}}})["data"])
    if ko:
        soft("설명·키워드·홍보 문구·URL", lambda: patch("appStoreVersionLocalizations", ko["id"], {
            k: meta[k] for k in ("description", "keywords", "promotionalText", "supportUrl", "marketingUrl")}))
        screenshots(ko["id"])
    return vid


def screenshots(loc_id):
    files = sorted(glob.glob(os.path.join(STORE, "screens", "*.png")))
    if not files:
        todo.append("스크린샷 파일이 없습니다 (docs/store/screens)")
        return
    sets = call("GET", f"/v1/appStoreVersionLocalizations/{loc_id}/appScreenshotSets", {"limit": 50})["data"]
    target = next((s for s in sets if s["attributes"]["screenshotDisplayType"] == "APP_IPHONE_67"), None)
    if target is None:
        target = call("POST", "/v1/appScreenshotSets", body={"data": {
            "type": "appScreenshotSets", "attributes": {"screenshotDisplayType": "APP_IPHONE_67"},
            "relationships": {"appStoreVersionLocalization": {"data": {"type": "appStoreVersionLocalizations", "id": loc_id}}}}})["data"]
    old = call("GET", f"/v1/appScreenshotSets/{target['id']}/appScreenshots", {"limit": 20})["data"]
    names = [o["attributes"].get("fileName") for o in old]
    want = [os.path.basename(f) for f in files]
    ok = all((o["attributes"].get("assetDeliveryState") or {}).get("state") in ("COMPLETE", "UPLOAD_COMPLETE") for o in old)
    if names == want and ok:
        print("스크린샷: 이미 같은 파일이 올라가 있습니다")
        return
    for o in old:
        call("DELETE", f"/v1/appScreenshots/{o['id']}", soft=True)
    for f in files:
        soft(f"스크린샷 {os.path.basename(f)}",
             lambda f=f: upload("appScreenshots", "appScreenshotSet", "appScreenshotSets", target["id"], f))


def build(app_id, vid):
    # 방금 올린 빌드가 아직 처리 중이면 최대 20분 기다린다
    import time
    for _ in range(40):
        latest = call("GET", "/v1/builds", {"filter[app]": app_id, "sort": "-uploadedDate", "limit": 1})["data"]
        if not latest or latest[0]["attributes"].get("processingState") != "PROCESSING":
            break
        print(f"빌드 {latest[0]['attributes']['version']} 처리 중 — 기다립니다")
        time.sleep(30)
    builds = call("GET", "/v1/builds", {"filter[app]": app_id, "filter[preReleaseVersion.version]": VERSION,
                                        "filter[processingState]": "VALID", "filter[expired]": "false",
                                        "sort": "-uploadedDate", "limit": 1})["data"]
    if not builds:
        todo.append("연결할 빌드가 없습니다 (TestFlight 처리 완료된 1.0.0 빌드가 필요)")
        return
    b = builds[0]
    soft(f"빌드 {b['attributes']['version']} 연결", lambda: call(
        "PATCH", f"/v1/appStoreVersions/{vid}/relationships/build", soft=True,
        body={"data": {"type": "builds", "id": b["id"]}}))


def review_detail(vid, meta):
    try:
        d = call("GET", f"/v1/appStoreVersions/{vid}/appStoreReviewDetail", soft=True).get("data")
    except ApiError:
        d = None
    attrs = {"notes": meta["reviewNotes"], "demoAccountRequired": False}
    # 심사 연락처: 공개 저장소에 두지 않고 비공개 저장소(ios-certificates)에서 읽음
    contact_path = os.environ.get("REVIEW_CONTACT_PATH")
    if contact_path and os.path.exists(contact_path):
        attrs.update(json.load(open(contact_path)))
        print("심사 연락처: 비공개 저장소에서 읽음")
    if d:
        soft("심사 메모", lambda: patch("appStoreReviewDetails", d["id"], attrs))
        a = d["attributes"]
    else:
        soft("심사 메모", lambda: call("POST", "/v1/appStoreReviewDetails", soft=True, body={"data": {
            "type": "appStoreReviewDetails", "attributes": attrs,
            "relationships": {"appStoreVersion": {"data": {"type": "appStoreVersions", "id": vid}}}}}))
        a = {}
    if not all(a.get(k) for k in ("contactFirstName", "contactLastName", "contactPhone", "contactEmail")):
        todo.append("심사 연락처(이름·전화번호·이메일): App Store Connect → 앱 → iOS 앱 1.0 → '앱 심사 정보'에서 입력")


def iaps(app_id):
    shot = os.path.join(STORE, "iap_review.png")
    items = call("GET", f"/v1/apps/{app_id}/inAppPurchasesV2", {"limit": 50})["data"]
    for iap in items:
        pid = iap["attributes"]["productId"]
        state = iap["attributes"].get("state")
        try:
            have = call("GET", f"/v2/inAppPurchases/{iap['id']}/appStoreReviewScreenshot", soft=True).get("data")
        except ApiError:
            have = None
        if not have and os.path.exists(shot):
            soft(f"{pid} 심사 스크린샷", lambda iap=iap: upload(
                "inAppPurchaseAppStoreReviewScreenshots", "inAppPurchaseV2", "inAppPurchases", iap["id"], shot))
        if state == "MISSING_METADATA":
            missing = []
            for label, path in (("가격", f"/v2/inAppPurchases/{iap['id']}/iapPriceSchedule"),
                                ("판매 지역", f"/v2/inAppPurchases/{iap['id']}/inAppPurchaseAvailability"),
                                ("심사 스크린샷", f"/v2/inAppPurchases/{iap['id']}/appStoreReviewScreenshot")):
                try:
                    if not call("GET", path, soft=True).get("data"):
                        missing.append(label)
                except ApiError:
                    missing.append(label)
            try:
                locs = call("GET", f"/v2/inAppPurchases/{iap['id']}/inAppPurchaseLocalizations", soft=True)["data"]
                missing += [f"설명({l['attributes']['locale']}: {l['attributes'].get('state')})" for l in locs
                            if l["attributes"].get("state") not in ("PREPARE_FOR_SUBMISSION", "APPROVED", None)]
                if not locs:
                    missing.append("설명")
            except ApiError:
                missing.append("설명")
            print(f"  빠진 것: {missing or '알 수 없음 (스크린샷 처리 중일 수 있음)'}")
        print(f"인앱결제 {pid}: 상태 {state}")


def submit(app_id, vid):
    # 첫 인앱결제는 앱 버전과 함께 제출해야 한다: 준비된 상품을 먼저 제출 대기열에 넣는다
    for iap in call("GET", f"/v1/apps/{app_id}/inAppPurchasesV2", {"limit": 50})["data"]:
        if iap["attributes"].get("state") == "READY_TO_SUBMIT":
            soft(f"{iap['attributes']['productId']} 제출 대기", lambda iap=iap: call(
                "POST", "/v1/inAppPurchaseSubmissions", soft=True, body={"data": {
                    "type": "inAppPurchaseSubmissions",
                    "relationships": {"inAppPurchaseV2": {"data": {"type": "inAppPurchases", "id": iap["id"]}}}}}))
    subs = call("GET", "/v1/reviewSubmissions", {"filter[app]": app_id, "filter[platform]": "IOS", "limit": 10})["data"]
    active = [s for s in subs if s["attributes"]["state"] in ("WAITING_FOR_REVIEW", "IN_REVIEW", "UNRESOLVED_ISSUES")]
    if active:
        print(f"이미 심사 중입니다: {active[0]['attributes']['state']}")
        return
    sub = next((s for s in subs if s["attributes"]["state"] == "READY_FOR_REVIEW"), None)
    if sub is None:
        sub = call("POST", "/v1/reviewSubmissions", soft=True, body={"data": {
            "type": "reviewSubmissions", "attributes": {"platform": "IOS"},
            "relationships": {"app": {"data": {"type": "apps", "id": app_id}}}}})["data"]
    try:
        call("POST", "/v1/reviewSubmissionItems", soft=True, body={"data": {
            "type": "reviewSubmissionItems",
            "relationships": {"reviewSubmission": {"data": {"type": "reviewSubmissions", "id": sub["id"]}},
                              "appStoreVersion": {"data": {"type": "appStoreVersions", "id": vid}}}}})
    except ApiError as e:
        if "already" not in str(e).lower():
            raise
    patch("reviewSubmissions", sub["id"], {"submitted": True})
    summary("## 심사에 제출했습니다\n\n승인되면 App Store Connect에서 **이 버전 출시**를 눌러야 스토어에 나옵니다(수동 출시).")


def main():
    meta = json.load(open(os.path.join(STORE, "ko.json")))
    bundle_id = sys.argv[1]
    app = find_app(bundle_id)
    if app is None:
        sys.exit("::error::앱이 없습니다")
    app_id = app["id"]
    app_level(app_id)
    app_info(app_id, meta)
    pricing(app_id)
    vid = version(app_id, meta)
    if vid:
        build(app_id, vid)
        review_detail(vid, meta)
    iaps(app_id)
    todo.append("앱 개인정보(데이터 수집 답변): App Store Connect → 앱 → 앱 개인정보 — API로는 못 합니다. "
                "답변 안내는 docs/store/PRIVACY.md")

    wants_submit = os.path.exists(os.path.join(STORE, "SUBMIT"))
    if wants_submit and vid:
        try:
            submit(app_id, vid)
        except ApiError as e:
            problems.append(f"심사 제출: {str(e)[:800]}")
            print(f"::warning::심사 제출 실패: {str(e)[:1500]}")

    text = "## 스토어 준비 결과\n\n"
    if todo:
        text += "### 직접 해 주셔야 할 일\n" + "".join(f"- {t}\n" for t in todo) + "\n"
    if problems:
        text += "### 실패한 단계\n" + "".join(f"- {p}\n" for p in problems)
    summary(text)


if __name__ == "__main__":
    main()
