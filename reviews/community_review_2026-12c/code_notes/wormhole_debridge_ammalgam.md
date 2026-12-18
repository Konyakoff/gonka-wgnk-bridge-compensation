> **Примечание к публикации.** Рабочая заметка от 13.12.2026: разбор опубликованного кода — что происходит с токеном,
> присланным на адрес контракта. Решения по контрактам — в `registers/contract_payee_notes.csv`; пути `01_raw/…` ведут
> в `evidence/01_raw/` рядом с этой папкой.

Проверка только по опубликованному коду и сырым данным из `01_raw`; файлы не менялись, сеть не использовалась. Строки указаны по номерам внутри файлов-дампов. Сигнатуры функций сверены с селекторами из `eth/txs` расчётом keccak.

Общий вывод: токен с НОВЫМ адресом, пришедший простым переводом (или выпуском) на любой из трёх контрактов, никому не зачисляется, и в сегодняшнем коде нет функции, которой его можно вывести — ни постороннему, ни администратору. Единственный путь — замена кода контракта (обновление прокси).

---

## 1. Wormhole Token Bridge — прокси `0x3ee18b22…` → `BridgeImplementation` `0x381752f5…`

**Q1. Токен с новым адресом, простой перевод.**
- **Зачисление.** Никому. Учёт ведётся одним числом на адрес токена: `mapping(address => uint256) outstandingBridged` (`/contracts/bridge/BridgeState.sol`, стр. 1293–1294). Оно растёт только в `bridgeOut`, который вызывается из `_transferTokens` на фактически внесённую сумму: `amount = balanceAfter - balanceBefore;` (`/contracts/bridge/Bridge.sol`, стр. 1896–1907, 1919–1921). Простой перевод его не трогает.
- **Вывод.** Токены наружу отправляет только `_completeTransfer` (`Bridge.sol`, стр. 2139–2222: `SafeERC20.safeTransfer(transferToken, transferRecipient, transferAmount);`). Для него нужно подписанное хранителями сообщение от зарегистрированного моста другой сети: `require(verifyBridgeVM(vm), "invalid emitter");`. Перед выплатой уменьшается счётчик: `setOutstandingBridged(token, outstandingBridged(token) - normalizedAmount);` (стр. 2230–2232). При счётчике 0 вычитание откатывает транзакцию (pragma `^0.8.0`, проверяемая арифметика).
- **Посторонний.** Не может: внеся новый токен через `transferTokens`, он вернёт не больше внесённого.
- **Функции спасения.** Нет: ни rescue/sweep/withdraw, ни владельца или роли администратора в коде.
- **Обновление (отдельно от «сегодня»).** `upgrade(bytes memory encodedVM)` (`/contracts/bridge/BridgeGovernance.sol`, стр. 1420–1433) открыта всем, но принимает только управляющее сообщение: `wormhole().parseAndVerifyVM(encodedVM)`, затем проверки `vm.emitterChainId != governanceChainId()` и `vm.emitterAddress != governanceContract()` (стр. 1456–1475). По `eth/basics`: `governanceChainId()=1`, `governanceContract()=0x…04`, слот администратора прокси пуст. Кто подписывает такие сообщения, из этого дампа не видно: проверка идёт в основном контракте Wormhole `0x98f3c9e6…`, его кода в дампе нет.

**Q2. Тот же адрес.**
- На момент снимка — да, без действий со стороны моста. Баланс 431.159991680 WGNK равен `outstandingBridged(WGNK)` = 43115999168 (8 знаков) и равен обёрнутому выпуску 238.159991680 + 193.00000000.
- Выплата держателям обёрнутых токенов идёт с баланса моста по адресу токена из сообщения (`transferToken = IERC20(_truncateAddress(transfer.tokenAddress));`, стр. 2162–2166).
- Оговорка: мост не различает обёрнутые токены «до» и «после» снимка. После снимка WGNK продолжали входить и выходить: баланс сейчас 2956.515050280 (`eth/basics`), 21 входящий и 19 исходящих переводов после блока снимка (`eth/transfers`). Текущего значения `outstandingBridged` в сырых данных нет. Если восстановить ровно 431.16, а обёрнутых токенов в других сетях сейчас больше, погашение пойдёт «кто первый».

**Q3. Чьи токены по состоянию на стороне Ethereum.**
- Балансов по владельцам нет. Есть только общий счётчик `outstandingBridged(address token)` (`/contracts/bridge/BridgeGetters.sol`, стр. 1631–1633) и признак `isTransferCompleted(bytes32)`.
- Владельцы — держатели обёрнутых токенов в других сетях; с Ethereum их не видно.

**Q4.** Не применимо (не пул).

---

## 2. deBridge — прокси `0x43de2d77…` → `DeBridgeGate` `0x797161bc…`

**Q1. Токен с новым адресом, простой перевод.**
- **Зачисление.** Никому. Учёт идёт по идентификатору актива `keccak256(abi.encodePacked(_chainId, _tokenAddress))` (`contracts/transfers/DeBridgeGate.sol`, `getDebridgeId`, стр. 1008–1010) — у нового адреса он другой. Поля `balance` и `collectedFees` меняются только в `_send` и `_claim`; при отправке считается фактически внесённое: `_amount = token.balanceOf(address(this)) - balanceBefore;` (стр. 708–711).
- **Вывод через `claim`.** `_claim` требует `if (!debridge.exist) revert DebridgeNotFound();` и делает `debridge.balance -= _amount + _autoParams.executionFee;` (стр. 883–888). Сверх учтённого остатка — откат (pragma `^0.8.7`). Нужны и подписи валидаторов (`_checkConfirmations`, стр. 574–587).
- **Вывод через `withdrawFee`.** Отдаёт только `collectedFees - withdrawnFees`; при нуле — `revert NotEnoughReserves()` (стр. 513–515).
- **Посторонний и администратор.** Посторонний не может. Администратор (`DEFAULT_ADMIN_ROLE`) может сменить `feeProxy` и `signatureVerifier`, но неучтённый излишек этим не достаётся — упирается в те же вычитания.
- **Функции спасения.** Нет.
- **Обновление (отдельно).** `upgradeTo` и `upgradeToAndCall` с модификатором `ifAdmin` (`if (msg.sender == _getAdmin())`) в `@openzeppelin/contracts/proxy/transparent/TransparentUpgradeableProxy.sol`. Адрес администратора в слоте EIP-1967 — `0xe4427af3555cd9303d728c491364fadfdd7494fe` (`eth/basics`, одинаков на снимке и сейчас). Кто им управляет и кто держит `DEFAULT_ADMIN_ROLE` — не видно из кода.

**Q2. Тот же адрес.**
- Да, без действий: учёт привязан к старому адресу и лежит в хранилище шлюза.
- Баланс шлюза 5.927672490 сходится с учётом до единицы: `balance` 3.833672490 (заблокировано под обёрнутый токен) + невыведенные комиссии 2.094000000.
- Баланс не менялся со снимка. В `bridges/hyperevm.json` поле `balance` на той стороне то же — 3833672490.
- Замечание по данным: в `hyperevm.json` поле `wrapped_token` = `0x…0001`, а `total_supply` = None — выпуск обёрнутого токена там фактически не прочитан. Адрес токена в `getDebridge_raw` — `0xdca43b4fe8331a5cdb10a8e8a98649f6ba7de4ea`.

**Q3. Чьи токены и комиссии.**
- **Балансов по владельцам нет.** Есть запись на актив `getDebridge(bytes32)` → структура `DebridgeInfo`, поле `balance` («total locked assets», `contracts/interfaces/IDeBridgeGate.sol`).
- **Комиссии.** `getDebridgeFeeInfo(bytes32)` → структура `DebridgeFeeInfo`, поля `collectedFees` («total collected fees») и `withdrawnFees`. Доля комиссий в балансе шлюза = `collectedFees - withdrawnFees`.
- **Значения для WGNK** (`eth/extra/debridge_gate.json`, идентификатор `0x0ce1b9ac…df9c`, совпал с моим расчётом): `balance` = 3833672490, `collectedFees` = 2094000000, `withdrawnFees` = 0. То есть 2.094 WGNK — комиссия протокола (0.1 % от внесённых 4 + 2090 WGNK), 3.83367249 — обеспечение. Блок чтения в файле не указан.
- **Кто выводит комиссии.** Только адрес `feeProxy`: `function withdrawFee(bytes32 _debridgeId) external override nonReentrant onlyFeeProxy`, проверка `if (feeProxy != msg.sender) revert FeeProxyBadRole();` (стр. 136–139, 510–527).
- **Куда.** На сам `feeProxy`: `IERC20Upgradeable(getDebridge[_debridgeId].tokenAddress).safeTransfer(feeProxy, amount);`. Сейчас это `0xc2bac0db5b18b0c3225581ba14bd0b448c623636` — прокси, код его реализации в дампе отсутствует; что он делает дальше — не видно из кода. Администратор может сменить адрес: `setFeeProxy(address) external onlyAdmin` (стр. 531–533).

**Q4.** Не применимо.

---

## 3. Пара Ammalgam — прокси `0xd0162a98…` → `AmmalgamPair` `0x5c0d8196…`

Важно: на блоке снимка реализация была другой — `0x6f16b065a2a004f3e614564d22c77cd91c0a43e3` (`eth/basics`, слот implementation). Её кода в дампах нет. Всё ниже — по текущей реализации.

**Q1. Токен с новым адресом, простой перевод.**
- **Зачисление.** Никому. Два токена пары заданы один раз при инициализации и сеттера нет: `(tokenX, tokenY, tokenData) = factory.generateTokensWithinFactory();` (`lib/core-v1/contracts/tokens/TokenController.sol`, `_initialize`, стр. 3727–3743). По `underlyingTokens()` это старый WGNK и USDT.
- **Вывод.** Единственное место отправки токенов — `transferAssets` (`lib/core-v1/contracts/AmmalgamPair.sol`, стр. 1131–1138): `SafeERC20.safeTransfer(_tokenX, to, amountXAssets);` и то же для `_tokenY`. Третий токен не упоминается ни в одной функции.
- **Посторонний, `skim`/`sync`.** Работают только с балансами X и Y (см. Q4). Третий токен ни постороннему, ни администратору недоступен.
- **Функции спасения.** Нет. Единственная привилегированная функция — `updateExternalLiquidity` с проверкой `if (msg.sender != factory.feeToSetter()) revert Forbidden();` (стр. 3745–3754, 3798); токены она не двигает.
- **Обновление (отдельно).** Реализация берётся из маяка `0xf6ef8febba67e70640d5f293c8fe3ea35906990a`. Прокси сам переключается при следующем вызове (`lib/core-v1/contracts/proxy/PairBeaconProxy.sol`, `_fallback`: `bool upgrading = beaconImplementation != currentImplementation;`). Кто управляет маяком — не видно из кода (кода маяка в дампах нет). Обновление после снимка уже было.

**Q2. Тот же адрес.** Нет, само не восстановится.
- Резервы, доли и долги лежат в хранилище пары и сейчас другие: резерв WGNK 24 096.119723982 против 2 892.400789834 на снимке, резерв USDT 225.454608 против 414.534632 (`getReserves()` в `eth/basics`).
- Если баланс WGNK пары станет меньше учтённого резерва — расчёт `_tokenX.balanceOf(address(this)) + rawTotalAssets(BORROW_X) - rawTotalAssets(DEPOSIT_X) - _reserveXAssets` (`getNetBalances`, стр. 4381–4391) уйдёт в минус и откатит транзакцию. Через него идут `mint`, `swap`, `deposit`, `borrow`, `repay`, `liquidate`, `skim`, `sync` (все вызывают `accrueSaturationPenaltiesAndInterest`). `sync` резерв вниз не опускает.
- Если сумму добавить сверх текущего баланса — это излишек, см. Q4.
- Как именно «восстановление на месте» изменит баланс пары — из кода пары не видно; это зависит от контракта токена.

**Q3. Чьи токены.**
- Да, видно. Доли — отдельные токены ERC-20, адреса возвращает `tokens(uint256 tokenType)` (`TokenController.sol`, стр. 3850–3855). Индексы: `DEPOSIT_L = 0` (доля ликвидности), `DEPOSIT_X = 1`, `DEPOSIT_Y = 2`, `BORROW_L = 3`, `BORROW_X = 4`, `BORROW_Y = 5` (`lib/core-v1/contracts/interfaces/tokens/ITokenController.sol`). У каждого обычный `balanceOf(account)`.
- Итоги по паре — `totalAssetsAndShares(bool withInterest)` (стр. 3922). Пересчёт доли в WGNK и USDT — как в `burn` (`AmmalgamPair.sol`, стр. 146–154).
- На WGNK в паре претендуют не только держатели `DEPOSIT_L`, но и вкладчики `DEPOSIT_X`; есть и должники. До снимка дважды вызывалась `borrowLiquidity` (селектор `0x8726b94c` в `eth/txs`). Адреса токенов-долей и балансы на снимке в сырых данных не прочитаны.
- 1000 единиц первой ликвидности выпущены на фабрику: `mintId(DEPOSIT_L, msg.sender, address(factory), MINIMUM_LIQUIDITY, MINIMUM_LIQUIDITY);` (стр. 109).

**Q4. Утверждение про простой перевод в пул.**
- **Для токенов X и Y — подтверждается.** Обе функции без проверки вызывающего (только `lock`):
  - `function skim(address to) external virtual lock { (,, uint256 balanceXAssets, uint256 balanceYAssets) = accrueSaturationPenaltiesAndInterest(to, DEFAULT_INTEREST_PERIOD); transferAssets(to, balanceXAssets, balanceYAssets); }` (стр. 1002–1008) — излишек над учётом уходит на любой указанный адрес.
  - `function sync() external virtual lock { … updateReservesAndReference(_reserveXAssets, _reserveYAssets, _reserveXAssets + extraXAssets, _reserveYAssets + extraYAssets); }` (стр. 1012–1018) — излишек вливается в резервы, то есть достаётся нынешним держателям долей, а не держателям на снимке.
- **Уточнение.** Тот же излишек первым может забрать любой и другими путями: `deposit(to)` записывает его вкладом на `to` (стр. 306–322), `swap` считает входом (стр. 205–208), `repay(onBehalfOf)` гасит им чужой долг (стр. 495–503).
- **Для токена, который не X и не Y.** Не происходит ничего: `skim` и `sync` его не видят, он остаётся на адресе пары без владельца и без способа вывода.

---

## Сводная таблица

| Контракт | Токен с новым адресом кому-то зачислен | Можно вывести сегодня | Вариант «тот же адрес» восстанавливает обеспечение | Уверенность |
|---|---|---|---|---|
| Wormhole Token Bridge `0x3ee18b22…` | нет | нет, никем; только после обновления через управляющее сообщение Wormhole | да на момент снимка (431.15999168 = счётчик = обёрнутый выпуск); после снимка счётчик менялся, текущего значения в данных нет | высокая |
| DeBridgeGate `0x43de2d77…` | нет | нет, никем; только после обновления администратором прокси `0xe4427af3…` | да: 3.83367249 обеспечение + 2.094 комиссия, которую может забрать только `feeProxy` | высокая |
| Пара Ammalgam `0xd0162a98…` | нет | нет, никем; только после смены реализации в маяке `0xf6ef8feb…` | нет: резервы сейчас другие; излишек забирает любой (`skim`) или он уходит нынешним держателям долей (`sync`), недостача блокирует пару | высокая для нового адреса; средняя для того же адреса |

Что не проверялось (кода нет в дампах): основной контракт Wormhole, проверяющий подписи контракт и `feeProxy` deBridge, токены-доли, фабрика, маяк и реализация пары Ammalgam на блоке снимка.
