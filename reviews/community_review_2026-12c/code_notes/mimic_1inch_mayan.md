> **Примечание к публикации.** Рабочая заметка от 13.12.2026: разбор опубликованного кода — что происходит с токеном,
> присланным на адрес контракта. Решения по контрактам — в `registers/contract_payee_notes.csv`; пути `01_raw/…` ведут
> в `evidence/01_raw/` рядом с этой папкой.

Файлы не менялись, сеть не использовалась. Пути `sources_txt/`, `basics/`, `transfers/`, `txs/` — относительно `<analysis-dir>/01_raw/eth/`. Три дампа Depositor (`0x167a…`, `0xcd65…`, `0x6378…`) побайтно одинаковы (`cmp`). Селекторы посчитаны keccak-256 от сигнатур из исходников.

---

## 1. Mimic Depositor
Клоны `0xcd654003…b2c7` (vault `0xa9298e4a…6f0a`) и `0x63784572…43ff` (vault `0x764d8c21…f5ef`), реализация `0x167a8711…7ed8`.

**Q1. Можно ли вывести новый токен, кем и куда.**
Да, но только одной функцией и только в smart vault. Файл `contracts/primitives/Depositor.sol`, функция `call`:
```
function call(address token, uint256 amount) external override authP(authParams(token, amount)) {
    if (amount == 0) amount = getTaskAmount(token);
    _beforeDepositor(token, amount);
    ...
        ERC20Helpers.approve(token, smartVault, amount);
        ISmartVault(smartVault).collect(token, getTokensSource(), amount);
```
- **Кто вправе.** Тот, кому разрешил внешний контракт Authorizer. Файл `@mimic-fi/v3-authorizer/contracts/Authorized.sol`: `modifier authP(uint256[] memory params) { _authenticate(msg.sender, msg.sig, params); _; }` и `return IAuthorizer(authorizer).isAuthorized(who, address(this), what, how);`. Реализации Authorizer в дампе нет, поэтому список допущенных адресов и ограничения по параметрам (токен, сумма) — не видно из кода.
- **Куда.** Получатель не выбирается вызывающим: это всегда `smartVault`. Он задаётся один раз в `contracts/base/BaseTask.sol` (`smartVault = config.smartVault;`, комментарий «it cannot be changed once set»), сеттера нет. Других функций, перемещающих токены (rescue, sweep, withdraw), в цепочке Depositor → Task → Base*Task нет.
- **Посторонний** забрать токен себе не может: даже при доступе к `call` токен уйдёт только в vault.

Настройки, которые должны пропустить новый токен (значения из `basics/<адрес>.json`, одинаковы у обоих клонов, на снимке и сейчас):
- **Список токенов** (`contracts/base/TokenIndexedTask.sol`): `if (!isTokenAllowed(token)) revert TaskTokenNotAllowed(token);`. `tokensAcceptanceType()` = 0, то есть `DenyList` (`enum TokensAcceptanceType { DenyList, AllowList }`). Новый токен разрешён по умолчанию, пока его не внесли в список запрета. Содержимое списка — не видно из кода.
- **Порог суммы** (`contracts/base/TokenThresholdTask.sol`, `_beforeTokenThresholdTask`): `uint256 convertedAmount = threshold.token == token ? amount : amount.mulDown(_getPrice(token, threshold.token));`, затем `if (!isValid) revert TaskTokenThresholdNotMet(...)`. `defaultTokenThreshold()` = DAI (`0x6b17…1d0f`), min = 100·10^18, max = 0. Сумма нового токена должна стоить не меньше 100 DAI по оракулу vault. Есть ли у оракула цена нового токена — не видно из кода.
- **Оракул** (`contracts/base/BaseTask.sol`, `_getPrice`): `if (priceOracle == address(0)) revert TaskSmartVaultPriceOracleNotSet(smartVault);`. Цена берётся из фида либо из подписанных данных в хвосте calldata (`getPrice(base, quote, extraCallData)`). В интерфейсе оракула объявлена ошибка `PriceOracleMissingFeed`; реализации оракула в дампе нет.
- **Газ** (`contracts/base/GasLimitedTask.sol`): `getGasLimits()` = gasPriceLimit 100 gwei, txCostLimitPct 2 %. В `_afterGasLimitedTask` при `config.txCostLimitPct > 0 && amount > 0` вызывается `_getPrice(ISmartVault(this.smartVault()).wrappedNativeToken(), token)` — нужна ещё цена WETH → новый токен, и стоимость транзакции не должна превышать 2 % суммы.
- **Пауза, таймлок, лимит объёма**: `isPaused()` = false, `getTimeLock()` и `defaultVolumeLimit()` нулевые — не мешают. Индивидуальные пороги и лимиты по токену (`customTokenThreshold(token)`, `customVolumeLimit(token)`) — не видно (нужен аргумент).

**Q2. Внутренний учёт.**
Учёта по счетам нет, берётся весь баланс: `getTaskAmount` возвращает `ERC20Helpers.balanceOf(token, getTokensSource())`, а `getTokensSource()` возвращает `address(this)`. После перевода Depositor увеличивает «balance connector» уже в vault: `_increaseBalanceConnector(token, amount)` → `ISmartVault(smartVault).updateBalanceConnector(nextBalanceConnectorId, token, amount, true)`; `getBalanceConnectors()` = previous 0, next `0xf7e4ba33…57f5`. Следствие по `BaseTask.getTaskAmount` (`ISmartVault(smartVault).getBalanceConnector(previousBalanceConnectorId, token)`): токен, отправленный прямо на vault в обход Depositor, следующие задачи через коннектор не увидят.

**Q3. Называет ли состояние адрес назначения.**
Да: `smartVault()` (`address public override smartVault;`, «Smart Vault reference»). По коду это единственное место, куда Depositor отдаёт токены. Сам Depositor описан как «Task that can be used as the origin to start any workflow», то есть входная воронка, а не владелец. Кто распоряжается vault, определяет Authorizer (`authorizer()` = `0xbf3ce1d9…812b` у `0xcd65…`, `0x07295c35…3cac` у `0x6378…`); кто стоит за ним — не видно из кода.

**Q4. Путь токена дальше.**
Depositor даёт vault разрешение и вызывает `collect`, vault забирает токен себе, сумма записывается на коннектор `next`. Дальше в дампе есть только интерфейс `@mimic-fi/v3-smart-vault/contracts/interfaces/ISmartVault.sol`: из vault токен уходит через `withdraw(address token, address recipient, uint256 amount)`, `execute(address connector, bytes data)` (обмен или мост) либо `call(address target, bytes data, uint256 value)`. Пример задачи вывода в дампе — `contracts/primitives/Withdrawer.sol`: `ISmartVault(smartVault).withdraw(token, recipient, amount);` с хранимым `recipient`.
Какие задачи подключены к этим двум vault и какой у них получатель — не видно из кода. Достоверно виден один переход (Depositor → vault). До адреса под ключом или мультисигом нужен как минимум ещё один перевод из vault; точное число переходов и конечный адрес из дампа не определить.

**Q5. Сверка с историей.**
- **`0xcd65…`** — согласуется. Единственный исходящий перевод (блок 26382386, 665,261132225 WGNK → vault `0xa9298e4a…`): отправитель EOA `0xb3afb6db…0790` → контракт `0x9e0a5387…2dbd`, селектор `0xd05c2c94` = `execute(address[],bytes[],bool)` (сигнатура из `IRelayer`) → на Depositor селектор `0x3bd9ef28` = `call(address,uint256)`. `transferFrom` по токену вызвал сам vault, получатель — vault.
- В той же трассе Depositor делает STATICCALL самому себе с `0x4fd49efd` = `smartVault()`. Это строка `this.smartVault()` из `_afterGasLimitedTask`, то есть ветка с оракулом цены реально исполнялась.
- Сумма вывода равна сумме первых шести входящих, значит забран был весь баланс. Три более поздних поступления (425,32228912 WGNK) лежат без движения: баланс на снимке равен текущему (блок чтения 26621426).
- **`0x6378…`** — 5 входящих (14,149828131 WGNK), исходящих нет, вызовов контракта нет. Чтению кода не противоречит, но и не подтверждает его. Причина простоя (порог 100 DAI, отсутствие цены, никто не вызвал) — не видно.
- Расхождений нет. Что `0x9e0a…` — именно Mimic Relayer и что `0xb3af…` его допущенный исполнитель, из дампа прямо не следует (совпал только селектор).

---

## 2. FeeCollector
Прокси BeaconProxy `0x90cbe4bd…1de5`, реализация `0x544e62df…6569`.

**Q1. Можно ли вывести новый токен, кем и куда.**
Да, на любой адрес по выбору вызывающего, но вызывать может только `operator`. Файл `contracts/BalanceManager.sol`:
```
function transfer(IERC20 token, address to, uint256 amount) external onlyOwner {
    token.safeTransfer(to, amount);
}
```
Так же закрыты `batchTransfer(bytes)`, `approve(IERC20 token, address to)`, `batchApprove`, `arbitraryCalls(targets, arguments, values)` (произвольные вызовы от имени контракта), `unwrapTo`, `rescueEther`.
- **Проверка доступа** — `contracts/FeeCollector.sol`: `modifier onlyOwner() override { if (msg.sender != operator) revert OnlyOwner(); _; }`.
- **Варианты без модификатора** (двухаргументный `arbitraryCalls`, `arbitraryCallsWithEthCheck`, `arbitraryCallsWithTokenCheck`) внутри вызывают трёхаргументный `arbitraryCalls ... public payable onlyOwner`, так что постороннему они тоже закрыты.
- **Списков токенов и предварительной настройки нет.**
- **Смена оператора**: `function setOperator(address newOperator) external { if (msg.sender != _OWNER) revert AccessDenied(); ...`. `_OWNER` — `private immutable`, view-функции нет; кто это — не видно из кода.
- **Оговорка про прокси**: реализацию отдаёт beacon `0xd25c6f02…4d51` (`basics`, eip1967.beacon). Его исходника среди трёх дампов нет; кто может сменить реализацию — не видно.

**Q2. Внутренний учёт.**
Нет ни одного mapping балансов; функции работают с фактическим балансом токена. Неучтённый токен не застревает: оператор выводит его обычным `transfer`.

**Q3. Называет ли состояние адрес назначения.**
Адреса назначения в состоянии нет. `operator()` = `0xa98f85f5…04e4` — это тот, кто вправе распоряжаться всем балансом и вызывать что угодно от имени контракта. Он же подписывает за контракт по ERC-1271: в `isValidSignature` стоит `if (signer == operator) magicValue = this.isValidSignature.selector;`. По коду это управляющий с полным доступом к средствам, назначаемый скрытым `_OWNER`; чьи это средства экономически — из кода не видно.

**Q4.** Не относится.

**Q5. Сверка с историей.**
`transfers`: 30 входящих, 0 исходящих WGNK по блок 26475449; баланс 15,424602599 на снимке и 86,336892526 сейчас. `txs`: вызовов контракта, связанных с WGNK, нет. История согласуется с тем, что токен сам никуда не уходит, но функцию вывода не подтверждает и не опровергает: оператор WGNK ни разу не трогал. Расхождений нет.

---

## 3. Mayan FulfillHelper
Адрес `0x3e07be15…9497`, не прокси.

**Q1. Можно ли вывести новый токен, кем и куда.**
Да, напрямую — только `guardian`, на любой адрес. Файл `src/FulfillHelper.sol`:
```
function sweepToken(address token, uint256 amount, address to) public {
    require(msg.sender == guardian, 'only guardian');
    IERC20(token).safeTransfer(to, amount);
}
```
- **Списков токенов нет**: `swapProtocols`, `mayanProtocols`, `blacklist` — это адреса протоколов, не токены. Предварительная настройка не нужна.
- **`solver`** вправе вызывать только `fulfillWithERC20` (`if (msg.sender != solver) { revert UnknownSolver(); }`). Прямого вывода лежащего остатка эта функция не даёт: в исполнение идёт только прирост баланса за время обмена (`fulfillAmount = IERC20(fulfillToken).balanceOf(address(this)) - fulfillAmount;`), ограниченный сверху (`if (fulfillAmount > expectedAmount) { fulfillAmount = expectedAmount; }`).
- **Косвенный путь для solver** кодом не закрыт: `maxApproveIfNeeded(tokenIn, swapProtocol, amountIn)` выдаёт протоколу обмена безлимит, а `swapProtocol.call(swapData)` — произвольные данные, сумма в которых не привязана к `amountIn`. Сработает ли это и куда уйдёт результат, зависит от контрактов `swapProtocol` и `mayanProtocol`, которых в дампе нет, — не видно из кода.
- **Посторонний** не может: обе ветки закрыты проверкой `msg.sender`.

**Q2. Внутренний учёт.**
Учёта по счетам нет. Контракт транзитный: считает разницу баланса до и после обмена, а излишек сверх `expectedAmount` просто остаётся на адресе. Присланный со стороны токен лежит, пока его не заберёт guardian через `sweepToken`.

**Q3. Называет ли состояние адрес назначения.**
Адреса назначения в состоянии нет.
- `solver()` = `0x754dcfb2…c024` (`address public immutable solver`) — единственный исполнитель сделок и источник входного токена: `IERC20(tokenIn).safeTransferFrom(msg.sender, address(this), amountIn);`. Права забрать остаток напрямую у него нет.
- `guardian()` = `0xf767bca5…ef5` — администратор: выводит любой токен и ETH (`sweepToken`, `sweepEth`), включает протоколы, ведёт чёрный список, передаёт роль в два шага (`changeGuardian` / `claimGuardian`; `nextGuardian()` = 0).
- Владельца остатков код не называет.

**Q4.** Не относится.

**Q5. Сверка с историей.**
Согласуется.
- `transfers`: 75 входящих и 75 исходящих WGNK, каждый раз в одной транзакции. Все исходящие идут на `0xd78d199f…3bae`. Чистый результат каждой транзакции положительный: остаётся малый излишек, как и следует из ограничения `expectedAmount`.
- Сумма излишков 394,601535048 WGNK точно равна текущему балансу (на снимке 9,899325007). Весь WGNK на этом адресе — накопленные остатки исполнения; `sweepToken` по WGNK не вызывался ни разу.
- `txs`: во всех 19 прочитанных транзакциях отправитель — solver `0x754dcfb2…c024`, вызов напрямую, селектор `0x21af54c6` = `fulfillWithERC20(...)`; `transferFrom` вызывает `0xd78d199f…` на себя. Это соответствует `maxApproveIfNeeded(fulfillToken, mayanProtocol, fulfillAmount)` и последующему `fulfillOrder` / `fulfillSimple`.
- Оговорка: трассы прочитаны для 19 из 75 исходящих транзакций (14 до снимка из 41 и 5 после); остальные видны только как переводы. Что `0xd78d199f…` входит в `mayanProtocols`, проверить по файлам нельзя (mapping с аргументом).

---

## Сводная таблица

| Контракт | Можно ли вывести новый токен | Кем | Куда | Уверенность |
|---|---|---|---|---|
| Depositor `0xcd65…b2c7` | да, при условиях: цена у оракула vault, сумма ≥ 100 DAI, газ ≤ 2 %, токен не в списке запрета | адрес, допущенный Authorizer `0xbf3c…812b` (состав не виден; по истории — `0x9e0a…2dbd` по команде EOA `0xb3af…0790`) | только smart vault `0xa929…6f0a`; дальше не видно | высокая по механизму и адресату; средняя по тому, что условия для нового токена выполнятся |
| Depositor `0x6378…43ff` | да, при тех же условиях | адрес, допущенный Authorizer `0x0729…3cac` (состав не виден; вызовов в истории нет) | только smart vault `0x764d…f5ef`; дальше не видно | высокая по коду; средняя по практике (старый WGNK не выводился ни разу) |
| FeeCollector `0x90cb…1de5` | да, без условий | `operator()` = `0xa98f…04e4`; оператора меняет скрытый `_OWNER` | любой адрес по выбору оператора | высокая (оговорка: реализацию может сменить владелец beacon `0xd25c…4d51`, его код не смотрели) |
| FulfillHelper `0x3e07…9497` | да, без условий | `guardian()` = `0xf767…ef5` через `sweepToken`; solver `0x754d…c024` — только косвенно через обмен | любой адрес по выбору guardian | высокая по guardian; низкая по косвенному пути solver |
