# 실제 이득이 있을 때만 예금을 옮기는 에이전트

[English](deposit-strategy.en.md) · [두 은행 데모](banking-agents.ko.md)

[한국어 설명 영상](../media/deposit-strategy/demo.ko.mp4) · [한국어 자막](../media/deposit-strategy/demo.ko.srt) · [Multi-View 전체 녹화](../media/deposit-strategy/multiview-full.mp4)

은행의 주요 조작부를 가리지 않도록 화면 하단에 작은 설명 자막을 넣었습니다. 편집 영상은 실제 Multi-View 장면과 표시된 증거 스크린샷을 사용하며, 전체 녹화에는 OCR 대기와 화면 보정도 포함됩니다.

에이전트는 화면의 금리표, 계좌 명의와 유동성 조건을 확인하고 계산한 뒤 RPA Sandbox로 가상 은행 거래를 실행합니다. 표시 금리가 높다는 이유만으로 이동하지 않습니다. 중도해지 이자, 포기하는 계약 이자, 수수료, 최소 가입금액, 자금이 필요한 날짜를 함께 비교합니다.

![RPA Sandbox Multi-View에서 확인한 두 개인 은행 화면](../media/deposit-strategy/multiview.png)

## 상황 A: 당일 가입한 예금을 더 유리한 상품으로 이동

재현 가능한 출발 상태를 만들기 위해 Gildong 은행에 100만 원, 12개월, 연 2.9% 예금을 먼저 개설합니다. 출금 계좌는 홍길동 개인 계좌 `520-100-000121`, 도착 계좌는 같은 사람의 RPA 개인 계좌 `210-100-000121`입니다. 앞선 결제 데모에서 사용한 법인 계좌와는 다릅니다.

중도해지 예상 이자가 0원이고 실습 수수료가 없을 때, 유지 시 만기 예상 이자는 29,000원입니다. 조건에 맞는 RPA 12개월 연 3.2% 상품의 예상 이자는 32,000원입니다. 계산상 개선액은 `0 + 32,000 − 29,000 = 3,000원`이며, 최소 이득 1,000원과 유동자금 50만 원 유지 조건도 확인합니다.

진행 순서는 금리와 양쪽 명의 확인 → 기존 예금 준비 → 실제 해지 견적 확인 → 이동 판단 → 한 번만 해지 → 원금 이체 → 입금 확인 → 새 예금 가입 → 계약 및 양쪽 잔액 검증입니다. 새 예금 이자는 만기 예상액이며, 가입 즉시 벌어들인 수익이 아닙니다.

![원금·실시간 이자 계산·예상 만기이자를 확인한 기존 예금 가입 화면](../media/deposit-strategy/source-deposit-review.png)

![도착 은행 화면에서 확인한 예금 금리와 상품 조건](../media/deposit-strategy/destination-rates.png)

![실제 중도해지 견적: 지급이자 0원, 예상 지급액 100만 원](../media/deposit-strategy/source-early-redemption-quote.png)

이체 영수증 ID는 **ac995d0c-e8b3b27a**입니다. 도착 은행에서도 재예치 전 잔액 **4,250,000원**을 독립적으로 확인했습니다.

![같은 명의 계좌로 이체한 영수증](../media/deposit-strategy/transfer-complete.png)

![같은 달력 만기일과 예상 이자 32,000원을 확인한 새 예금 가입 화면](../media/deposit-strategy/new-deposit-review.png)

새 유지 중인 계약은 **44a91adb-d3f374c9**이며, 원금 100만 원·연 3.2%·실시간 이자 계산·표시 만기일 2027년 11월 30일입니다. 최종 입출금 잔액은 Gildong **4,125,000원**, RPA **3,250,000원**입니다. 새 예금 100만 원을 합하면 원금 총액이 보존됩니다. 예상 개선액 3,000원을 이미 벌었다는 뜻은 아닙니다.

![새 예금 가입 영수증](../media/deposit-strategy/new-deposit-opened.png)

![실제 은행 화면에서 확인한 새 예금 유지 상태](../media/deposit-strategy/new-contract.ko.png)

## 상황 B: 오래 보유한 예금은 유지

이 상황은 추가 은행 거래를 하지 않는 계산 사례입니다. 같은 연 2.9% 예금을 2026년 6월 3일에 가입하여 11월 30일까지 180일 보유했고, 원래 만기인 2027년 6월 3일까지 돈이 필요하다고 가정합니다.

| 비교 항목 | 금액 또는 조건 |
| --- | --- |
| 기존 예금 유지 | 만기 예상 이자 29,000원 |
| 연 0.3% 중도해지 이자, 원 미만 절사 | 1,479원 |
| 새 12개월 연 3.2% 상품 | 자금 필요일 이후 만기이므로 제외 |
| 가입 가능한 3개월 연 2.4%, 90일 상품 | 예상 이자 5,917원 |
| 유지 대비 증감 | `1,479 + 5,917 − 29,000 = −21,604원` |

결론은 **유지(KEEP)**입니다. 계산용 사례이거나 KEEP인 판단 결과로는 실제 거래 드라이버를 실행할 수 없습니다.

![실제 VNC 화면에서 확인한 한·영 판단 설명 페이지](../media/deposit-strategy/decision.ko.png)

## 에이전트와 자동화의 역할

AI 에이전트는 VNC 화면을 해석하고 다음 행동을 정합니다. 계산기는 검토 가능한 산술 연산을 수행하며 자체적으로 언어 모델을 호출하지 않습니다. Python 드라이버는 RPA Sandbox의 authoring 구현을 이용해 UI 입력과 OCR 검증을 기록합니다. 은행 거래에 브라우저 DOM 선택자나 은행 API를 사용하지 않습니다. 제출 기록이 있으면 무작정 재시도하지 않고 영수증과 원장을 확인해야 합니다.

계산은 달력 날짜 기준으로 기존 계약과 교체 상품 하나를 비교합니다. 남은 현금의 이자는 0%, 반복 재예치는 없으며 실습에는 세금이 없습니다. 앱의 실제 정산은 경과시간과 원 단위 절사를 사용하므로 표시 만기일이 같아도 정확한 만기 시각은 다를 수 있습니다. 실제 은행 수익을 예측하는 서비스가 아닌 가상 교육 예제입니다.

레포 루트에서 유지 사례를 다시 계산할 수 있습니다.

```sh
python3 examples/gildong-bank/strategy/planner.py \
  examples/gildong-bank/strategy/case-hold.json --output /tmp/decision-hold.json
```

VM 설정과 Windows 게스트의 별도 라이선스 안내는 [Windows·VirtualBox·VNC 가이드](../sandbox/windows-virtualbox-vnc.ko.md)를 참고하세요.

양쪽 은행 포트의 `/deposit_strategy.html?lang=ko`에서 읽기 전용 한·영 판단 설명을 볼 수 있습니다. 저장된 사례 파일에서 숫자를 생성하며, 다음 명령으로 다시 만들 수 있습니다.

```sh
python3 examples/gildong-bank/strategy/render_report.py \
  examples/gildong-bank/strategy/decision-live.json \
  examples/gildong-bank/strategy/decision-hold.json \
  --output examples/gildong-bank/deposit_strategy.html
```
