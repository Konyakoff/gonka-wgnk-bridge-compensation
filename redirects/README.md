# Accepted requests to change the payout address

The rule, the checks and the limits: [redirect_form/README.md](../redirect_form/README.md) · [по-русски](../redirect_form/README.ru.md). The form: <https://konyakoff.github.io/gonka-wgnk-bridge-compensation/>

**EN.** Three files, written only by the robot (`redirect_form/tools/process_issues.py`) after all checks:

- `requests.csv` and `requests.jsonl` — every accepted request, in the order of acceptance. Rows are never changed
  or removed. Each row carries two signatures over the same text: one by the key of `address_1`, one by the key of
  `address_2`.
- `status.csv` — what the requests mean, per address 1. It is derived from the requests and rewritten in the same
  commit; `redirect_form/tools/verify_requests.py` fails if it does not match.

These three files are not listed in `SHA256SUMS`: they change with every accepted request. They are checked by
`redirect_form/tools/verify_requests.py --online --history` instead — every signature, every chain fact and the
history of the files.

**The rule: two different requests — the payout is not issued.**

| `state` in `status.csv` | Meaning |
|---|---|
| `redirect` | every accepted request for this `address_1` names the same `address_2`: the compensation calculated for `address_1` is to be delivered to `address_2` |
| `not_issued` | the accepted requests for this `address_1` name different addresses 2: its payout is not sent to anyone and stays listed; the right to it is kept, and what happens to it can only be decided by a vote of the network's governance |

Why: a thief who holds the key of address 1 gains nothing by filing a second request — the payout is then not
issued, not sent to him; and an owner whose signature was obtained by deceit can stop the redirect by filing a
request of their own. An address 1 that is in neither state has no accepted request: its payout goes to the address
in the register as before.

Columns of `requests.csv`:

| Column | Meaning |
|---|---|
| `request_no` | row number, from 1 |
| `accepted_at_utc` | when the robot accepted the request |
| `address_1` | the payee of the register whose key is stolen (EIP-55 form) |
| `address_2` | the delivery address named by the request |
| `evidence_tx` | the transaction in which address 1 itself sent WGNK to address 2, not later than Ethereum block 26,476,573 |
| `block_number`, `block_hash` | the Ethereum block named in the signed text — it shows the signatures were fresh |
| `signature_1` | signature of address 1 (personal_sign / EIP-191) over the text below, in normal form (low s, v = 27/28) |
| `signature_2` | signature of address 2 over the same text, same form |
| `issue_number` | the GitHub issue the request came in |

`requests.jsonl` has the same rows plus `issue_created_at_utc` (the time the block age was measured against) and
`contact_enc` (the optional contact, encrypted; only the holder of the private key can read it).

Columns of `status.csv`: `address_1`, `state`, `address_2` (empty when not issued), `request_nos` (the rows of
`requests.csv` behind this line, separated by spaces).

The signed text is one line, rebuilt from the row:

```
Gonka WGNK bridge compensation. I control the address <address_1> and ask that the compensation calculated for it be sent to <address_2>. This is not a transaction: it moves no funds and gives no approvals. Ethereum block <block_number>, hash <block_hash>.
```

How to verify everything yourself (Python 3.10+, nothing to install for the offline part):

```bash
git clone https://github.com/Konyakoff/gonka-wgnk-bridge-compensation && cd gonka-wgnk-bridge-compensation
python redirect_form/tools/verify_requests.py             # both signatures of every row, texts, register, eligible list, numbering, status.csv
python redirect_form/tools/verify_requests.py --online    # plus the chain facts, read from two public Ethereum nodes
python redirect_form/tools/verify_requests.py --history   # plus the git history of this folder: no row ever removed or changed, rows added only by the robot
```

One row can also be pasted (as the JSON of the request) into "Check a request" on the form's page. A row removed
from the files would not show in this check — `--history` (a full clone) and the releases of the package, each of
which contains this folder, show it.

---

**RU.** Три файла; их пишет только робот (`redirect_form/tools/process_issues.py`) после всех проверок:

- `requests.csv` и `requests.jsonl` — все принятые заявки в порядке принятия. Строки не меняются и не удаляются.
  В каждой строке две подписи под одним и тем же текстом: ключом `address_1` и ключом `address_2`.
- `status.csv` — что эти заявки означают по каждому адресу 1. Файл выводится из заявок и переписывается тем же
  коммитом; `redirect_form/tools/verify_requests.py` сообщает об ошибке, если он не совпадает.

Этих трёх файлов нет в `SHA256SUMS`: они меняются с каждой принятой заявкой. Их проверяет
`redirect_form/tools/verify_requests.py --online --history` — каждую подпись, каждый факт из блокчейна и историю
самих файлов.

**Правило: две разные заявки — выплата не выпускается.**

| `state` в `status.csv` | Что это значит |
|---|---|
| `redirect` | все принятые заявки для этого `address_1` называют один и тот же `address_2`: компенсацию, рассчитанную для `address_1`, нужно доставить на `address_2` |
| `not_issued` | принятые заявки для этого `address_1` называют разные адреса 2: его выплата не отправляется никому и остаётся в списке; право на неё сохраняется, и что с ней будет, может решить только голосование управления сети |

Зачем: вору, у которого есть ключ адреса 1, вторая заявка ничего не даёт — выплата тогда не выпускается, а не уходит
ему; а владелец, у которого подпись получили обманом, может остановить перенаправление, подав свою заявку. Если
адреса 1 нет ни в одном из состояний, принятых заявок по нему нет: выплата идёт на адрес из реестра, как и раньше.

Столбцы `requests.csv`:

| Столбец | Что это |
|---|---|
| `request_no` | номер строки, с 1 |
| `accepted_at_utc` | когда робот принял заявку |
| `address_1` | получатель из реестра, чей ключ украден (запись EIP-55) |
| `address_2` | адрес доставки, названный в заявке |
| `evidence_tx` | транзакция, в которой адрес 1 сам отправил WGNK на адрес 2 не позже блока Ethereum 26 476 573 |
| `block_number`, `block_hash` | блок Ethereum, названный в подписанном тексте: показывает, что подписи свежие |
| `signature_1` | подпись адреса 1 (personal_sign / EIP-191) под текстом выше, в нормальной форме (малое s, v = 27/28) |
| `signature_2` | подпись адреса 2 под тем же текстом, в той же форме |
| `issue_number` | обращение на GitHub, в котором пришла заявка |

В `requests.jsonl` те же строки и ещё два поля: `issue_created_at_utc` (время, от которого считался возраст блока)
и `contact_enc` (необязательный контакт в зашифрованном виде; прочитать может только владелец закрытого ключа).

Столбцы `status.csv`: `address_1`, `state`, `address_2` (пусто, если выплата не выпускается), `request_nos` (номера
строк `requests.csv`, на которых основана эта строка, через пробел).

Как проверить всё самому (Python 3.10+, для проверки без сети ничего ставить не нужно):

```bash
git clone https://github.com/Konyakoff/gonka-wgnk-bridge-compensation && cd gonka-wgnk-bridge-compensation
python redirect_form/tools/verify_requests.py             # обе подписи каждой строки, тексты, реестр, список пар, нумерация, status.csv
python redirect_form/tools/verify_requests.py --online    # плюс факты из блокчейна с двух открытых узлов Ethereum
python redirect_form/tools/verify_requests.py --history   # плюс история git этой папки: ни одна строка не удалена и не изменена, строки добавлял только робот
```

Одну строку можно также вставить (как JSON заявки) в поле «Проверить заявку» на странице формы. Удалённую из
файлов строку эта проверка не покажет — её покажут `--history` (полный клон) и выпуски пакета: в каждом есть эта
папка.
