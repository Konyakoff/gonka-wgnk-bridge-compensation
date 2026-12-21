// Texts of the page, English and Russian. Plain text only: the page inserts them with textContent, never as HTML.
// The robot's replies (the same codes as redirect_form/tools/verify_request.py) are in data/messages.json.
const WHY_EN = 'A signature made with the key of address 1 cannot tell the owner from someone who stole the key — both ' +
  'hold it. Only something done before the theft and recorded on chain can. That is why address 2 must be an address ' +
  'to which address 1 itself sent WGNK not later than Ethereum block 26,476,573 (23 Nov 2026 08:15:11 UTC).';
const WHY_RU = 'Подпись ключом адреса 1 не отличает владельца от того, кто украл ключ: ключ есть у обоих. Отличить ' +
  'может только то, что сделано до кражи и записано в блокчейне. Поэтому адрес 2 — это адрес, на который адрес 1 сам ' +
  'отправил WGNK не позже блока Ethereum 26 476 573 (23.11.2026 08:15:11 UTC).';

export const TEXTS = {
  en: {
    title: 'Change of payout address — Gonka WGNK bridge compensation',
    lead: 'For a holder whose key was stolen: someone else also holds the key of an address that is in the ' +
      'compensation register. Here you ask that the compensation calculated for that address (“address ' +
      '1”) be delivered to another address (“address 2”). Everything is checked automatically, by rules' +
      ' that are the same for everyone.',
    local_test: 'LOCAL TEST COPY. This page is opened from a local computer, not from the published address. Do ' +
      'not submit requests from here.',
    rule_title: 'The rule',
    rule_1: 'Address 1 itself sent at least 1 WGNK to address 2 by a direct transfer not later than Ethereum block ' +
      '26,476,573 (23 Nov 2026 08:15:11 UTC — the first publication of the compensation rules).',
    rule_2: 'The request is signed with the keys of both addresses: address 1 and address 2 sign the same ' +
      'text. It is a signature under a text, not a transaction.',
    rule_3: 'Address 2 is an ordinary address controlled by a key, not a contract.',
    rule_two: 'Two different requests — the payout is not issued. If valid requests for one address 1 name ' +
      'different addresses 2, its payout is not sent to anyone: it stays listed, and what happens to it' +
      ' can only be decided by a vote of the network’s governance.',
    rule_two_why: 'Why: a thief who holds the key of address 1 gains nothing by filing a second request — the ' +
      'payout is then not issued, not sent to him. And an owner whose signature was obtained by deceit ' +
      'can stop the redirect by filing a request of their own.',
    safety_title: 'Before you sign anything',
    safety_1: 'No gas is needed. Do not send any money to address 1.',
    safety_2: 'This page never asks for a private key or a seed phrase. Anyone who asks for them is a thief.',
    safety_3: 'The genuine request is only a text that begins with “Gonka WGNK bridge compensation”. It is never a ' +
      'transaction and never an “approval”. If the wallet shows anything else, reject it.',
    safety_4: 'If the key of address 1 is held by an exchange or a custodial service, you cannot sign with it and ' +
      'this form cannot help.',
    safety_5: 'The key of address 2 must be one that only you hold.',
    public_note: 'The request is public: both addresses and both signatures are published in an open file. Only ' +
      'the optional contact is encrypted.',

    s1_title: 'Address 1 — the address in the register',
    s1_do: 'What to do: paste the address that is in the compensation register and whose key was stolen.',
    s1_why: 'Why: the register lists who is owed compensation. Only an address that is in it has something to redirect.',
    s1_label: 'Address 1',
    s1_owed: 'The register calculates for this address:',
    s1_owed_note: 'Three options of the compensation plan are shown; which one applies is decided separately. ' +
      'Native GNK, where present, is paid on the Gonka network and is not affected by this form.',
    option: 'Option {n}',
    nothing: '—',
    a_format: 'This is not an Ethereum address. An address is “0x” followed by 40 characters 0–9 and a–f.',
    a_checksum: 'The capital and small letters of this address do not match its built-in checksum. Most often one ' +
      'character is mistyped. Copy the address again from the wallet or from the block explorer.',
    a1_not_in_register: 'This address is not a payee of the register, so there is nothing to redirect. If you think ' +
      'the register is wrong about your address, report it:',
    a1_report_link: 'report a calculation error',
    a1_ok: 'The address is in the register.',
    a1_contract: 'This address is a smart contract. A contract has no key and cannot sign a text, so this form does ' +
      'not cover it.',
    a1_no_pairs: 'The address is in the register, but there is no address it may name: the data shows no direct ' +
      'transfer of 1 WGNK or more from it to an ordinary address before the boundary. The form cannot help; the ' +
      'compensation stays assigned to this address.',

    s2_title: 'Address 2 — where to deliver',
    s2_do: 'What to do: paste the address that should receive the compensation. You must hold its key — you ' +
      'will sign with it in step 3 — and that key must be safe.',
    s2_why: 'Why: ' + WHY_EN,
    s2_label: 'Address 2',
    a2_same: 'Address 2 is the same as address 1.',
    a2_not_eligible: 'This address cannot be named for this address 1: the chain shows no direct transfer of 1 WGNK ' +
      'or more from address 1 to it not later than block 26,476,573 (pools, routers, the bridge contract, other ' +
      'contracts and the attacker’s addresses do not count). ' + WHY_EN,
    a2_ok: 'This address can be named.',
    evidence: 'On {date} address 1 sent {amount} WGNK to this address by a direct transfer. ' +
      'Transfers that count: {n}, total {total} WGNK. Evidence transaction:',
    evidence_unchecked: 'The data does not hold the sender of this transaction; the robot will read it from the chain.',
    a2_kind_7702: 'Note: this address is a key address with an EIP-7702 delegation.',
    eligible_summary: 'Addresses this address 1 may name: {n}',
    s2_list_note: 'This list is public chain data: every address to which address 1 itself sent 1 WGNK or more by a ' +
      'direct transfer before the boundary.',
    use: 'Use',
    s2_check_twice: 'Check address 2 character by character: this is where the payout will go.',

    s3_title: 'Sign the text with both keys',
    s3_do: 'What to do: the page takes a recent Ethereum block and puts its number and hash into the text ' +
      'below. Sign exactly this text twice: with the key of address 1 (3a) and with the key of address ' +
      '2 (3b) — in the browser wallet or in any other tool. The order does not matter.',
    s3_why: 'Why the block: the hash of a block cannot be known before the block exists, so it shows that the' +
      ' signatures are fresh and not old ones used again. The robot accepts a block that is at most 24 ' +
      'hours older than the request.',
    s3a_title: 'Signature of address 1',
    s3a_why: 'Why: it shows that the request comes from a holder of the key of address 1 — the address in the ' +
      'register.',
    s3b_title: 'Signature of address 2',
    s3b_why: 'Why: the key of address 1 may also be in a thief’s hands. The signature of address 2 shows that ' +
      'whoever files the request controls the address that will receive the money.',
    s3_signer: 'Sign with: {address}',
    block_loading: 'Reading a recent Ethereum block…',
    block_ok: 'Block {number}, {date} ({age} ago).',
    block_failed: 'Could not read a block from the public Ethereum nodes. Press “Take a fresh block” or enter a ' +
      'block by hand below.',
    block_manual_ok: 'Block {number}, entered by hand. The robot will check that this block exists and is recent.',
    block_manual_bad: 'Enter the block number as digits and the block hash as “0x” and 64 characters 0–9, a–f.',
    block_old: 'Block {number}, {date} ({age} ago). It is more than an hour old — take a fresh one before signing.',
    s3_refresh: 'Take a fresh block',
    s3_manual: 'The block does not load? Enter it by hand',
    s3_manual_note: 'Open a block explorer (for example etherscan.io/blocks), take a block from the last few hours ' +
      'and copy its number and hash. A changed block changes the text, so sign after this.',
    s3_manual_number: 'Block number',
    s3_manual_hash: 'Block hash',
    s3_manual_apply: 'Use this block',
    s3_text_label: 'Text to sign (one line, do not change anything)',
    copy_text: 'Copy text',
    copy_json: 'Copy JSON',
    copied: 'Copied.',
    copy_failed: 'Could not copy — select the text and copy it by hand.',
    s3_way_a: 'A. Sign with the browser wallet',
    s3_way_a_note: 'For MetaMask, Rabby and similar wallets in this browser. The wallet must be on the account named' +
      ' above. It shows the text; check that it starts with “Gonka WGNK bridge compensation” and press ' +
      'Sign.',
    s3_sign_wallet: 'Sign with browser wallet',
    s3_way_b: 'B. Paste a signature made elsewhere',
    s3_way_b_note: 'Copy the text, sign it in another tool (see “How to sign” below) and paste the result here.',
    s3_sig_label: 'Signature (0x and 130 characters)',
    s3_sig_check: 'Check signature',
    wallet_none: 'No browser wallet is found on this page. Use way B: sign the text in another tool and paste the ' +
      'signature.',
    wallet_wrong_account: 'The wallet offers the account {account}, not address {n} ({wanted}). A signature of another ' +
      'account does not count here. Switch the wallet to {wanted}: open the list of accounts in the ' +
      'wallet, choose this account and, if the wallet asks, allow this site to see it. Then press the ' +
      'button again.',
    wallet_rejected: 'The wallet did not sign (the request was rejected or closed). Nothing was sent anywhere.',
    wallet_waiting: 'Look at the wallet: it should show the text above. Check it and press Sign.',
    sig_format: 'This is not a signature of the expected form: “0x” followed by 130 characters 0–9 and a–f ' +
      '(65 bytes). Copy the whole signature, without spaces.',
    sig_values: 'The signature has the right length, but its last byte (v) is not 0, 1, 27 or 28 or its numbers are ' +
      'out of range. It was probably damaged while copying, or it is not a personal_sign signature.',
    sig_other_key: 'The signature is valid, but it was made by {signer}, not by address {n} ({wanted}) — or the ' +
      'signed text differs by a character (most often an extra space or a line break). Sign exactly the' +
      ' text above with the key of address {n}.',
    sig_other_address: 'This signature was made by address {m}, not by address {n}. It belongs in the box of part 3{part}; ' +
      'here the key of address {n} must sign.',
    sig_trailing_newline: 'The signature was made by address {n}, but over the text with a line break added at the end. ' +
      'Sign the text without the final line break (the “Copy text” button copies it correctly).',
    sig_hex_as_text: 'The signature was made by address {n}, but over the hexadecimal form of the text typed as ' +
      'ordinary text. In the tool, choose text (UTF-8) input and paste the text itself.',
    sig_ok: 'The signature is made by address {n} over this text.',
    howto_title: 'How to sign (three ways, the simplest first; the same for each of the two addresses)',
    howto_1: 'Browser wallet (MetaMask, Rabby and similar): switch the wallet to the account that must sign ' +
      'and press “Sign with browser wallet”. The wallet opens a “Signature request” window with the ' +
      'text. This is the personal_sign method: a text signature, no gas, nothing is sent to the ' +
      'network. For the other address, switch the account in the wallet and press the button of the ' +
      'other part.',
    howto_2: 'A web tool that signs messages: MyEtherWallet → Message → Sign Message, or Etherscan → Verified ' +
      'Signatures → Sign Message. Connect the wallet of the address that must sign, paste the copied text, sign, and copy the ' +
      'signature (the long value starting with 0x, in MyEtherWallet the field “sig”) into box B.',
    howto_3: 'Offline, for those who use the command line: Foundry “cast wallet sign” with the text in quotes ' +
      '(it signs a text as personal_sign by default), or the 10-line Python script redirect_form/tools/sign_offline_example.py ' +
      'from the repository. Paste the result into box B.',
    howto_pitfalls: 'Common mistakes: a line break or a space added at the end of the text; the text pasted into a ' +
      'field that expects hexadecimal data; signing “typed data” (EIP-712) or a transaction instead of a message. ' +
      'Hardware wallets (Ledger, Trezor) sign such a text through MetaMask, Rabby or MyEtherWallet in the same way.',

    s4_title: 'Contact (optional)',
    s4_do: 'What to do: if you want, leave a way to reach you — e-mail, Telegram or another. You can skip this step.',
    s4_why: 'Why: only for a question about delivery. The contact is encrypted in your browser; only the owner of ' +
      'the decryption key can read it. It decides nothing: the request is judged by the rule alone, and nobody ' +
      'will ask you for keys or payments through it.',
    s4_label: 'Contact, up to 300 characters',
    contact_count: '{bytes} of {max} bytes used.',
    contact_too_long: 'Too long for encryption: {bytes} bytes, the limit is {max}. Non-Latin letters take two bytes ' +
      'each — shorten the text.',

    s5_title: 'Submit the request',
    s5_do: 'What to do: press “Prepare the request”, then open it on GitHub and press “Submit new issue” there ' +
      'without changing the text.',
    s5_why: 'Why: there is no server behind this page. The request is filed as a public GitHub issue; a robot ' +
      '(GitHub Actions) repeats every check and adds the accepted request to a public file that anyone can re-check.',
    s5_prepare: 'Prepare the request',
    s5_final_warning: 'Last check: is address 2 exactly the address you control? If another valid request for the same ' +
      'address 1 names a different address, the payout is not issued to anyone.',
    s5_open_issue: 'Open the request on GitHub',
    s5_account_note: 'A GitHub account is needed (free). If the link is too long for your browser, create an issue ' +
      'with the template “Redirect request” by hand and paste the JSON below in a ```json block.',
    s5_json_label: 'The request (JSON)',
    s5_robot_title: 'What happens next',
    s5_robot_1: 'The robot rebuilds the text from the two addresses and the block, and checks both signatures, ' +
      'the register, the evidence transfer on chain (at least two independent nodes must agree) and the age of the ' +
      'block.',
    s5_robot_2: 'If everything holds, it adds a row to redirects/requests.csv, replies “accepted” and closes the ' +
      'issue. If not, it replies with the reason and closes the issue; the files are not touched.',
    s5_robot_3: 'If valid requests for one address 1 name different addresses 2, redirects/status.csv shows “not ' +
      'issued” for it and the robot says so in each of those issues. No person decides anything. Anyone' +
      ' can re-check the files with redirect_form/tools/verify_requests.py.',
    encrypt_failed: 'The contact could not be encrypted in this browser. Clear the contact field or use a current ' +
      'browser.',

    check_title: 'Check a request',
    check_do: 'What to do: paste the JSON of any request — yours or someone else’s from the public file.',
    check_why: 'Why: anyone can see that a published request really is signed by its address 1 and names an address ' +
      'allowed by the rule. The check runs in your browser and sends nothing.',
    check_label: 'Request (JSON)',
    check_run: 'Check',
    check_ok: 'The request is well-formed: address 1 is in the register, address 2 is allowed for it, and both ' +
      'signatures — of address 1 and of address 2 — are made over the text below. Not checked here (the' +
      ' robot does it on chain): that the block exists and is recent, and the evidence transfer itself.',
    footer: 'This page makes no requests except reading a recent block from public Ethereum nodes. No analytics, ' +
      'no cookies. Cryptography: @noble/hashes and @noble/secp256k1, pinned copies in vendor/.',
    footer_docs: 'Rules, limits and source code',
    footer_requests: 'Accepted requests (public files)',
    load_failed: 'The page could not load its data files. Reload the page.',
    age_min: '{n} min',
    age_h: '{n} h',
    asset_wgnk_v2: 'WGNK v2',
    asset_gnk_native: 'native GNK',
    asset_usdt: 'USDT',
    asset_usdc: 'USDC',
    asset_dai: 'DAI',
    asset_eth: 'ETH',
  },

  ru: {
    title: 'Смена адреса выплаты — компенсации по мосту Gonka WGNK',
    lead: 'Для владельца, у которого украли ключ: ключ адреса из реестра компенсаций есть у кого-то ещё. ' +
      'Здесь можно попросить, чтобы компенсацию, рассчитанную для этого адреса («адрес 1»), доставили ' +
      'на другой адрес («адрес 2»). Всё проверяется автоматически, по правилам, одинаковым для всех.',
    local_test: 'ЛОКАЛЬНАЯ ТЕСТОВАЯ КОПИЯ. Страница открыта с локального компьютера, а не с опубликованного ' +
      'адреса. Не отправляйте отсюда заявки.',
    rule_title: 'Правило',
    rule_1: 'Адрес 1 сам отправил не меньше 1 WGNK на адрес 2 прямым переводом не позже блока Ethereum 26 476 573 ' +
      '(23.11.2026 08:15:11 UTC — первая публикация правил компенсации).',
    rule_2: 'Заявка подписана ключами обоих адресов: адрес 1 и адрес 2 подписывают один и тот же текст. Это ' +
      'подпись под текстом, а не транзакция.',
    rule_3: 'Адрес 2 — обычный адрес, которым управляет ключ, а не контракт.',
    rule_two: 'Две разные заявки — выплата не выпускается. Если годные заявки для одного адреса 1 называют разные ' +
      'адреса 2, его выплата не отправляется никому: она остаётся в списке, и что с ней будет, может ' +
      'решить только голосование управления сети.',
    rule_two_why: 'Зачем: вору, у которого есть ключ адреса 1, вторая заявка ничего не даёт — выплата тогда не ' +
      'выпускается, а не уходит ему. А владелец, у которого подпись получили обманом, может остановить ' +
      'перенаправление, подав свою заявку.',
    safety_title: 'Прежде чем что-либо подписывать',
    safety_1: 'Газ не нужен. Не отправляйте деньги на адрес 1.',
    safety_2: 'Эта страница никогда не просит приватный ключ или сид-фразу. Тот, кто их просит, — вор.',
    safety_3: 'Настоящая заявка — это только текст, который начинается словами «Gonka WGNK bridge compensation». ' +
      'Это никогда не транзакция и не «разрешение» (approval). Если кошелёк показывает что-то другое — отклоните.',
    safety_4: 'Если ключ адреса 1 хранит биржа или кастодиальный сервис, подписать им нельзя, и эта форма не поможет.',
    safety_5: 'Ключ адреса 2 должен быть только у вас.',
    public_note: 'Заявка публична: оба адреса и обе подписи публикуются в открытом файле. Зашифрован только ' +
      'необязательный контакт.',

    s1_title: 'Адрес 1 — адрес из реестра',
    s1_do: 'Что сделать: вставьте адрес, который есть в реестре компенсаций и ключ которого украден.',
    s1_why: 'Зачем: в реестре записано, кому положена компенсация. Перенаправить можно только то, что рассчитано ' +
      'для адреса из реестра.',
    s1_label: 'Адрес 1',
    s1_owed: 'Реестр рассчитывает для этого адреса:',
    s1_owed_note: 'Показаны три варианта плана компенсаций; какой из них применяется, решается отдельно. Нативные ' +
      'GNK, если они есть, выплачиваются в сети Gonka, и эта форма на них не влияет.',
    option: 'Вариант {n}',
    nothing: '—',
    a_format: 'Это не адрес Ethereum. Адрес — это «0x» и 40 знаков 0–9 и a–f.',
    a_checksum: 'Большие и маленькие буквы этого адреса не сходятся с его встроенной контрольной суммой. Чаще всего ' +
      'это опечатка в одном знаке. Скопируйте адрес ещё раз из кошелька или из обозревателя блоков.',
    a1_not_in_register: 'Этого адреса нет среди получателей реестра, поэтому перенаправлять нечего. Если вы ' +
      'считаете, что реестр ошибся насчёт вашего адреса, сообщите об этом:',
    a1_report_link: 'сообщить об ошибке расчёта',
    a1_ok: 'Адрес есть в реестре.',
    a1_contract: 'Этот адрес — смарт-контракт. У контракта нет ключа, он не может подписать текст, поэтому форма ' +
      'его не охватывает.',
    a1_no_pairs: 'Адрес есть в реестре, но назвать ему некого: в данных нет прямого перевода от 1 WGNK с него на ' +
      'обычный адрес до границы. Форма не поможет; компенсация остаётся за этим адресом.',

    s2_title: 'Адрес 2 — куда доставить',
    s2_do: 'Что сделать: вставьте адрес, который должен получить компенсацию. Ключ от него должен быть у вас' +
      ' — им вы подпишете текст на шаге 3 — и этот ключ должен быть в безопасности.',
    s2_why: 'Зачем: ' + WHY_RU,
    s2_label: 'Адрес 2',
    a2_same: 'Адрес 2 совпадает с адресом 1.',
    a2_not_eligible: 'Этот адрес нельзя назвать для этого адреса 1: в блокчейне нет прямого перевода от 1 WGNK с ' +
      'адреса 1 на него не позже блока 26 476 573 (пулы, роутеры, контракт моста, другие контракты и адреса ' +
      'атакующего не считаются). ' + WHY_RU,
    a2_ok: 'Этот адрес можно назвать.',
    evidence: '{date} адрес 1 отправил на этот адрес {amount} WGNK прямым переводом. Подходящих переводов: {n}, ' +
      'всего {total} WGNK. Транзакция-доказательство:',
    evidence_unchecked: 'В данных нет отправителя этой транзакции; робот прочитает его из блокчейна.',
    a2_kind_7702: 'Примечание: этот адрес управляется ключом и имеет делегирование EIP-7702.',
    eligible_summary: 'Адреса, которые может назвать этот адрес 1: {n}',
    s2_list_note: 'Этот список — открытые данные блокчейна: все адреса, на которые адрес 1 сам отправил от 1 WGNK ' +
      'прямым переводом до границы.',
    use: 'Выбрать',
    s2_check_twice: 'Сверьте адрес 2 знак за знаком: именно сюда пойдёт выплата.',

    s3_title: 'Подпишите текст обоими ключами',
    s3_do: 'Что сделать: страница берёт свежий блок Ethereum и вставляет его номер и хеш в текст ниже. ' +
      'Подпишите именно этот текст дважды: ключом адреса 1 (3a) и ключом адреса 2 (3b) — в кошельке ' +
      'браузера или в любом другом инструменте. Порядок не важен.',
    s3_why: 'Зачем блок: хеш блока нельзя узнать до появления блока, поэтому он показывает, что подписи ' +
      'свежие, а не старые, пущенные в ход повторно. Робот принимает блок не старше 24 часов ' +
      'относительно заявки.',
    s3a_title: 'Подпись адреса 1',
    s3a_why: 'Зачем: она показывает, что заявку подаёт тот, у кого есть ключ адреса 1 — адреса из реестра.',
    s3b_title: 'Подпись адреса 2',
    s3b_why: 'Зачем: ключ адреса 1 может быть и в руках вора. Подпись адреса 2 показывает, что подающий заявку' +
      ' управляет адресом, который получит деньги.',
    s3_signer: 'Подписывает: {address}',
    block_loading: 'Читаю свежий блок Ethereum…',
    block_ok: 'Блок {number}, {date} ({age} назад).',
    block_failed: 'Не удалось прочитать блок с открытых узлов Ethereum. Нажмите «Взять свежий блок» или введите блок ' +
      'вручную ниже.',
    block_manual_ok: 'Блок {number}, введён вручную. Робот проверит, что такой блок существует и что он свежий.',
    block_manual_bad: 'Введите номер блока цифрами, а хеш блока — как «0x» и 64 знака 0–9, a–f.',
    block_old: 'Блок {number}, {date} ({age} назад). Ему больше часа — перед подписью возьмите свежий.',
    s3_refresh: 'Взять свежий блок',
    s3_manual: 'Блок не загружается? Введите его вручную',
    s3_manual_note: 'Откройте обозреватель блоков (например, etherscan.io/blocks), возьмите блок за последние ' +
      'несколько часов и скопируйте его номер и хеш. От блока зависит текст, поэтому подписывайте после этого.',
    s3_manual_number: 'Номер блока',
    s3_manual_hash: 'Хеш блока',
    s3_manual_apply: 'Использовать этот блок',
    s3_text_label: 'Текст для подписи (одна строка, ничего не меняйте)',
    copy_text: 'Скопировать текст',
    copy_json: 'Скопировать JSON',
    copied: 'Скопировано.',
    copy_failed: 'Не удалось скопировать — выделите текст и скопируйте вручную.',
    s3_way_a: 'А. Подписать кошельком в браузере',
    s3_way_a_note: 'Для MetaMask, Rabby и подобных кошельков в этом браузере. В кошельке должен быть выбран аккаунт,' +
      ' названный выше. Кошелёк покажет текст; убедитесь, что он начинается словами «Gonka WGNK bridge ' +
      'compensation», и нажмите «Подписать».',
    s3_sign_wallet: 'Подписать кошельком в браузере',
    s3_way_b: 'Б. Вставить подпись, сделанную в другом месте',
    s3_way_b_note: 'Скопируйте текст, подпишите его в другом инструменте (см. «Как подписать» ниже) и вставьте ' +
      'результат сюда.',
    s3_sig_label: 'Подпись (0x и 130 знаков)',
    s3_sig_check: 'Проверить подпись',
    wallet_none: 'Кошелёк в браузере на этой странице не найден. Воспользуйтесь способом Б: подпишите текст в ' +
      'другом инструменте и вставьте подпись.',
    wallet_wrong_account: 'Кошелёк предлагает аккаунт {account}, а не адрес {n} ({wanted}). Подпись другого аккаунта здесь ' +
      'не годится. Переключите кошелёк на {wanted}: откройте в кошельке список аккаунтов, выберите этот' +
      ' аккаунт и, если кошелёк спросит, разрешите этому сайту его видеть. Затем нажмите кнопку ещё ' +
      'раз.',
    wallet_rejected: 'Кошелёк не подписал (запрос отклонён или закрыт). Никуда ничего не отправлено.',
    wallet_waiting: 'Посмотрите в кошелёк: он должен показать текст выше. Сверьте его и нажмите «Подписать».',
    sig_format: 'Это не подпись ожидаемого вида: «0x» и 130 знаков 0–9 и a–f (65 байт). Скопируйте подпись целиком, ' +
      'без пробелов.',
    sig_values: 'Длина подписи верная, но её последний байт (v) не равен 0, 1, 27 или 28 либо числа вне допустимого ' +
      'диапазона. Скорее всего, подпись повредилась при копировании или это не подпись personal_sign.',
    sig_other_key: 'Подпись корректна, но сделана адресом {signer}, а не адресом {n} ({wanted}), — либо подписанный ' +
      'текст отличается на знак (чаще всего это лишний пробел или перевод строки). Подпишите в точности' +
      ' текст выше ключом адреса {n}.',
    sig_other_address: 'Эта подпись сделана адресом {m}, а не адресом {n}. Её место — в поле части 3{part}; здесь должен ' +
      'подписать ключ адреса {n}.',
    sig_trailing_newline: 'Подпись сделана адресом {n}, но под текстом с переводом строки в конце. Подпишите текст без ' +
      'завершающего перевода строки (кнопка «Скопировать текст» копирует его правильно).',
    sig_hex_as_text: 'Подпись сделана адресом {n}, но под шестнадцатеричной записью текста, введённой как обычный ' +
      'текст. В инструменте выберите ввод текстом (UTF-8) и вставьте сам текст.',
    sig_ok: 'Подпись сделана адресом {n} под этим текстом.',
    howto_title: 'Как подписать (три способа, от простого к сложному; одинаково для каждого из двух адресов)',
    howto_1: 'Кошелёк в браузере (MetaMask, Rabby и подобные): переключите кошелёк на аккаунт, который должен ' +
      'подписать, и нажмите «Подписать кошельком в браузере». Кошелёк откроет окно «Запрос подписи» с ' +
      'текстом. Это метод personal_sign: подпись под текстом, без газа, в сеть ничего не отправляется. ' +
      'Для второго адреса переключите аккаунт в кошельке и нажмите кнопку в другой части.',
    howto_2: 'Веб-инструмент для подписи сообщений: MyEtherWallet → Message → Sign Message или Etherscan → Verified ' +
      'Signatures → Sign Message. Подключите там кошелёк адреса, который должен подписать, вставьте скопированный текст, подпишите и ' +
      'скопируйте подпись (длинное значение на 0x, в MyEtherWallet — поле «sig») в поле Б.',
    howto_3: 'Офлайн, для тех, кто работает в командной строке: Foundry «cast wallet sign» с текстом в кавычках ' +
      '(по умолчанию подписывает текст как personal_sign) или скрипт на Python из 10 строк ' +
      'redirect_form/tools/sign_offline_example.py из репозитория. Результат вставьте в поле Б.',
    howto_pitfalls: 'Частые ошибки: перевод строки или пробел в конце текста; текст вставлен в поле, которое ждёт ' +
      'шестнадцатеричные данные; подписаны «типизированные данные» (EIP-712) или транзакция вместо сообщения. ' +
      'Аппаратные кошельки (Ledger, Trezor) подписывают такой текст так же — через MetaMask, Rabby или MyEtherWallet.',

    s4_title: 'Контакт (необязательно)',
    s4_do: 'Что сделать: если хотите, оставьте способ связи — почту, Telegram или другой. Этот шаг можно пропустить.',
    s4_why: 'Зачем: только на случай вопроса о доставке. Контакт шифруется в вашем браузере; прочитать его может ' +
      'только владелец ключа расшифровки. Он ни на что не влияет: заявку оценивает только правило, и через контакт ' +
      'никто не будет просить ключи или платежи.',
    s4_label: 'Контакт, до 300 знаков',
    contact_count: 'Занято {bytes} из {max} байт.',
    contact_too_long: 'Слишком длинно для шифрования: {bytes} байт при пределе {max}. Нелатинские буквы занимают по ' +
      'два байта — сократите текст.',

    s5_title: 'Отправьте заявку',
    s5_do: 'Что сделать: нажмите «Подготовить заявку», затем откройте её на GitHub и нажмите там «Submit new issue», ' +
      'не меняя текст.',
    s5_why: 'Зачем: за этой страницей нет сервера. Заявка подаётся как открытое обращение (issue) на GitHub; робот ' +
      '(GitHub Actions) повторяет все проверки и добавляет принятую заявку в открытый файл, который может ' +
      'перепроверить любой.',
    s5_prepare: 'Подготовить заявку',
    s5_final_warning: 'Последняя проверка: адрес 2 — это точно адрес, которым управляете вы? Если другая годная заявка ' +
      'для того же адреса 1 назовёт другой адрес, выплата не выпускается и никому не уходит.',
    s5_open_issue: 'Открыть заявку на GitHub',
    s5_account_note: 'Нужен аккаунт GitHub (бесплатный). Если ссылка слишком длинная для вашего браузера, создайте ' +
      'обращение по шаблону «Redirect request» вручную и вставьте JSON ниже в блок ```json.',
    s5_json_label: 'Заявка (JSON)',
    s5_robot_title: 'Что будет дальше',
    s5_robot_1: 'Робот заново соберёт текст из двух адресов и блока и проверит обе подписи, реестр, перевод-' +
      'доказательство в блокчейне (должны совпасть ответы не меньше двух независимых узлов) и возраст блока.',
    s5_robot_2: 'Если всё сходится, он добавит строку в redirects/requests.csv, ответит «accepted» и закроет ' +
      'обращение. Если нет — ответит с причиной и закроет обращение; файлы не меняются.',
    s5_robot_3: 'Если годные заявки для одного адреса 1 называют разные адреса 2, в redirects/status.csv для него' +
      ' появится «not issued», и робот скажет об этом в каждом из этих обращений. Ни один человек ' +
      'ничего не решает. Любой может перепроверить файлы скриптом redirect_form/tools/verify_requests.py.',
    encrypt_failed: 'Не удалось зашифровать контакт в этом браузере. Очистите поле контакта или откройте страницу в ' +
      'современном браузере.',

    check_title: 'Проверить заявку',
    check_do: 'Что сделать: вставьте JSON любой заявки — своей или чужой из открытого файла.',
    check_why: 'Зачем: любой может убедиться, что опубликованная заявка действительно подписана её адресом 1 и ' +
      'называет адрес, разрешённый правилом. Проверка идёт в вашем браузере и ничего не отправляет.',
    check_label: 'Заявка (JSON)',
    check_run: 'Проверить',
    check_ok: 'Заявка составлена верно: адрес 1 есть в реестре, адрес 2 для него разрешён, обе подписи — адреса' +
      ' 1 и адреса 2 — сделаны под текстом ниже. Здесь не проверяется (это делает робот по блокчейну): ' +
      'что блок существует и свежий и сам перевод-доказательство.',
    footer: 'Страница не делает запросов, кроме чтения свежего блока с открытых узлов Ethereum. Без аналитики и ' +
      'cookie. Криптография: @noble/hashes и @noble/secp256k1, закреплённые копии в vendor/.',
    footer_docs: 'Правила, ограничения и исходный код',
    footer_requests: 'Принятые заявки (открытые файлы)',
    load_failed: 'Странице не удалось загрузить файлы данных. Обновите страницу.',
    age_min: '{n} мин',
    age_h: '{n} ч',
    asset_wgnk_v2: 'WGNK v2',
    asset_gnk_native: 'нативные GNK',
    asset_usdt: 'USDT',
    asset_usdc: 'USDC',
    asset_dai: 'DAI',
    asset_eth: 'ETH',
  },
};
