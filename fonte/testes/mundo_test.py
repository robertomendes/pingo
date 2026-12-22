# Testes do mundo do Pingo: pingos por lição, loja com pergunta do troco, casa,
# roupas, meta, cofrinho com rendimento, bônus da família e sincronização entre aparelhos.
import asyncio, re, sys, os
sys.path.insert(0, os.path.dirname(__file__))
from sync_test import S, device, st, idle, check, errs, lesson
from playwright.async_api import async_playwright
OUT = '/home/claude/pingo/test/'

async def mundo(pg):
    return await pg.evaluate('''() => { const c = PINGO_TEST.db.criancas.find(x => x.id === PINGO_TEST.db.ativa) || PINGO_TEST.db.criancas[0]; const m = PINGO_TEST.mundo(c);
      return { carteira: m.carteira, cofre: m.cofre, tem: Array.from(m.tem).sort(), vestido: m.vestido, meta: m.meta, eventos: m.eventos, extrato: m.extrato.length }; }''')

async def digitar(pg, v):
    for ch in str(v): await pg.click(f'.painel-loja [data-act=lojaTecla][data-k="{ch}"]')
    await pg.click('.painel-loja [data-act=lojaOk]'); await idle(pg, 200)

async def comprar(pg, item, errar=False):
    await pg.click(f'[data-act=lojaItem][data-id="{item}"]'); await idle(pg, 200)
    q = await pg.locator('.painel-loja .tit').inner_text()
    ns = [int(x.replace('.', '')) for x in re.findall(r'\d[\d.]*', q)]
    certo = ns[0] - ns[1]
    if errar:
        await digitar(pg, certo + 10)
        check('Quase!' in await pg.locator('.painel-loja').inner_text(), 'errar o troco mostra a dica')
    await digitar(pg, certo)

async def main():
    async with async_playwright() as p:
        br = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
        A = await device(br, 'MA')
        await A.click('[data-act=contaModo][data-m=criar]')
        await A.fill('input[name=email]', 'mundo@x.com'); await A.fill('input[name=senha]', '12345678'); await A.check('input[name=ok]'); await A.click('button[type=submit]'); await idle(A)
        await A.fill('input[name=cpf]', '52998224725'); await A.click('[data-act=assinar]'); await idle(A, 2500)
        await A.fill('input[name=nome]', 'Bia'); await A.click('form[data-form=perfil] button[type=submit]'); await idle(A, 500)
        m = await mundo(A)
        check(m['carteira'] == 100 and 'Casa do Pingo' in await A.locator('main').inner_text(), 'criança nova ganha 100 pingos de presente e vê a casa no início')
        await A.screenshot(path=OUT + 'm_inicio.png', full_page=True)
        # regras de ganho (sem mexer no aparelho)
        r = await A.evaluate('''() => { const c = PINGO_TEST.db.criancas[0], ok = Array(5).fill({ deprimeira: true, acertou: true }), quase = [{ deprimeira: false, acertou: true }].concat(Array(4).fill({ deprimeira: true, acertou: true })), ruim = [{ deprimeira: false, acertou: false }].concat(Array(4).fill({ deprimeira: true, acertou: true }));
          const f = (hab, it) => PINGO_TEST.calcularPingos(c, hab, it).total;
          const base = { soma: f(0, ok), corrige: f(0, quase), revela: f(0, ruim), sub: f(9, ruim), maiores: f(19, ruim), tabuada: f(30, ok) };
          const h = c.historico; c.historico = [{ dia: new Date().toLocaleDateString('en-CA'), pingos: 110, ts: 1 }];
          base.teto = f(30, ok); c.historico = h;
          const u = c.ultimoDia, sq = c.sequencia; const d = new Date(); d.setDate(d.getDate() - 1); c.ultimoDia = d.toLocaleDateString('en-CA'); c.sequencia = 6; base.seq7 = f(0, ok); c.ultimoDia = u; c.sequencia = sq;
          return base; }''')
        check(r == {'soma': 15, 'corrige': 13, 'revela': 10, 'sub': 12, 'maiores': 15, 'tabuada': 20, 'teto': 10, 'seq7': 35}, 'regras: base 10, ×1,2/×1,5, capricho +5, corrigiu +3, 7 dias +20, teto 120/dia (%s)' % r)
        # lição de verdade
        await A.click('[data-act=comecar]')
        if await A.locator('[data-act=tecla]').count() == 0: await A.click('[data-act=modo]')
        for i in range(5):
            a, b = map(int, re.findall(r'\d+', await A.locator('.conta').get_attribute('aria-label')))
            for ch in str(a + b): await A.click(f'[data-act=tecla][data-k="{ch}"]')
            await A.click('[data-act=conferir]'); await A.click('[data-act=proxima]')
        await idle(A, 300)
        t = await A.locator('main').inner_text()
        check('+15' in t and 'Capricho' in t and 'Seu caixa: 100 + 15 = 115' in t, 'fim da lição mostra +15 pingos com a conta do caixa')
        await A.screenshot(path=OUT + 'm_fim.png', full_page=True)
        await A.click('[data-act=inicio]'); await lesson(A, wrong=True); await idle(A, 300)
        m = await mundo(A)
        check(m['carteira'] == 128, 'lição corrigida rende +13 (caixa 128)')
        # loja
        await A.click('.chip.moeda'); await idle(A, 300)
        check('Casa do Pingo' in await A.locator('h1').inner_text(), 'chip de pingos abre a casa do Pingo')
        await A.click('[data-act=mundoAba][data-aba=loja]'); await idle(A, 200)
        await A.click('[data-act=lojaItem][data-id=quadro]'); await idle(A, 200)
        t = await A.locator('.painel-loja').inner_text()
        check('Você tem 128 e o quadro custa 60. Quanto sobra?' in t and await A.locator('.painel-loja [data-act=lojaTecla]').count() == 10, 'comprar pergunta o troco com teclado numérico')
        await A.screenshot(path=OUT + 'm_loja_pergunta.png', full_page=False)
        await A.click('[data-act=lojaFechar]')
        await comprar(A, 'quadro', errar=True)
        m = await mundo(A)
        check(m['carteira'] == 68 and 'quadro' in m['tem'], 'errar uma vez mostra a dica e acertar compra o quadro (sobra 68)')
        check('Comprado!' in await A.locator('.painel-loja').inner_text(), 'aviso de comprado')
        await A.click('[data-act=lojaFechar]')
        await A.click('[data-act=lojaItem][data-id=cama]'); await idle(A, 200)
        check('Primeiro, compre o cômodo' in await A.locator('.painel-loja').inner_text(), 'móvel de cômodo fechado pede o cômodo antes')
        await A.click('[data-act=lojaCat][data-cat=veiculo]'); await A.click('[data-act=lojaItem][data-id=carro]'); await idle(A, 200)
        t = await A.locator('.painel-loja').inner_text()
        check('Faltam 1.432' in t, 'item caro mostra quanto falta (1500 − 68)')
        await A.click('[data-act=virarMeta]'); await idle(A, 200)
        check((await mundo(A))['meta'] == 'carro', 'virar meta')
        await A.click('[data-act=lojaCat][data-cat=roupa]')
        await comprar(A, 'bone')
        m = await mundo(A)
        check(m['vestido'].get('cabeca') == 'bone' and m['carteira'] == 38, 'comprar o boné já veste o Pingo')
        await A.click('[data-act=lojaFechar]'); await A.click('[data-act=vestir][data-id=bone]'); await idle(A, 200)
        check('cabeca' not in (await mundo(A))['vestido'], 'tocar no boné comprado tira a roupa')
        await A.click('[data-act=vestir][data-id=bone]'); await idle(A, 200)
        await A.screenshot(path=OUT + 'm_loja_roupas.png', full_page=True)
        # cofrinho
        await A.click('[data-act=mundoAba][data-aba=cofrinho]'); await idle(A, 200)
        await A.click('[data-act=guardar][data-v="20"]'); await idle(A, 200)
        m = await mundo(A)
        check(m['cofre'] == 20 and m['carteira'] == 18, 'guardar 20 no cofrinho')
        check('Domingo o cofrinho rende +1' in await A.locator('main').inner_text(), 'cofrinho mostra o rendimento de domingo (5% de 20 = 1)')
        r = await A.evaluate('''() => { const c = PINGO_TEST.db.criancas[0]; const sem = 7 * 86400000;
          return [PINGO_TEST.mundo(c, Date.now() + sem).cofre, PINGO_TEST.mundo(c, Date.now() + 3 * sem).cofre]; }''')
        check(r == [21, 23], 'rendimento semanal acumulado (%s)' % r)
        await A.screenshot(path=OUT + 'm_cofrinho.png', full_page=True)
        await A.click('[data-act=tirar][data-v="10"]'); await idle(A, 200)
        m = await mundo(A)
        check(m['cofre'] == 10 and m['carteira'] == 28, 'tirar 10 do cofrinho')
        await A.click('[data-act=mundoAba][data-aba=casa]'); await idle(A, 200)
        html = await A.locator('svg.cena').inner_html()
        check('#BFE0FF' in html and 'Quarto' in html and '300 pingos' in html and 'Carro do Pingo' not in html, 'casa desenha o quadro e mostra cômodos fechados com preço')
        check('minha meta' in (await A.locator('main').inner_text()).lower(), 'casa mostra a meta')
        await A.screenshot(path=OUT + 'm_casa.png', full_page=True)
        # extrato tem tudo
        check(m['extrato'] >= 7, 'extrato com presente, lições, compras e cofrinho (%d linhas)' % m['extrato'])
        # bônus dos pais
        await A.click('[data-act=inicio]'); await A.click('[data-act=abrirPais] >> nth=0')
        x, y = map(int, re.findall(r'\d+', await A.locator('h2').inner_text())); await A.fill('input[name=r]', str(x * y)); await A.click('button[type=submit]'); await idle(A, 500)
        check('Mundo do Pingo' in await A.locator('main').inner_text(), 'área dos pais tem o cartão do mundo do Pingo')
        await A.click('[data-act=bonus][data-v="20"]'); await idle(A, 300)
        check((await mundo(A))['carteira'] == 48, 'bônus da família +20')
        await A.screenshot(path=OUT + 'm_pais.png', full_page=True)
        await A.click('[data-act=voltarCrianca]'); await idle(A, 1500)
        # servidor e outro aparelho
        cri = [c for c in S.cri.values() if c['nome'] == 'Bia'][0]
        lic = [l for l in S.lic if l['crianca_id'] == cri['id']]
        check(len(cri['mundo']['ev']) == (await mundo(A))['eventos'] and sorted(l['pingos'] for l in lic) == [13, 15], 'servidor guardou os eventos e os pingos de cada lição')
        B = await device(br, 'MB')
        await B.fill('input[name=email]', 'mundo@x.com'); await B.fill('input[name=senha]', '12345678'); await B.click('button[type=submit]'); await idle(B)
        await B.click('.perfil'); await idle(B, 300)
        mA, mB = await mundo(A), await mundo(B)
        check(mA == mB, 'outro aparelho chega exatamente ao mesmo mundo (%s)' % mB)
        # cada aparelho compra sem ver o outro (48 pingos não pagam as duas); depois os dois juntam
        S.offline.add('MA')
        await B.click('.chip.moeda'); await B.click('[data-act=mundoAba][data-aba=loja]'); await B.click('[data-act=lojaCat][data-cat=roupa]'); await comprar(B, 'gravata'); await idle(B, 1500)
        await A.click('.chip.moeda'); await A.click('[data-act=mundoAba][data-aba=loja]'); await A.click('[data-act=lojaCat][data-cat=roupa]'); await comprar(A, 'oculos')
        S.offline.discard('MA'); await idle(A, 300)
        await A.reload(); await idle(A); await B.reload(); await idle(B)
        mA, mB = await mundo(A), await mundo(B)
        check(mA == mB and 'gravata' in mA['tem'] and 'oculos' not in mA['tem'] and mA['carteira'] == 8, 'compras simultâneas: os dois aparelhos chegam ao mesmo saldo e ele nunca fica negativo (%s, %d)' % (mA['tem'], mA['carteira']))
        # telas no celular
        await A.set_viewport_size({'width': 390, 'height': 844})
        await A.click('.chip.moeda'); await idle(A, 300); await A.screenshot(path=OUT + 'm_cel_casa.png', full_page=True)
        await A.click('[data-act=mundoAba][data-aba=loja]'); await A.click('[data-act=lojaCat][data-cat=casa]'); await A.click('[data-act=lojaItem][data-id=luminaria]'); await idle(A, 300); await A.screenshot(path=OUT + 'm_cel_loja.png')
        await A.click('[data-act=lojaFechar]'); await A.click('[data-act=mundoAba][data-aba=cofrinho]'); await idle(A, 300); await A.screenshot(path=OUT + 'm_cel_cofre.png', full_page=True)
        await A.evaluate("PINGO_TEST.novoEvento(PINGO_TEST.db.criancas[0], { k: 'bonus', v: 200 })"); await A.click('[data-act=mundoAba][data-aba=loja]'); await A.click('[data-act=lojaItem][data-id=sofa]'); await A.click('.painel-loja [data-act=lojaTecla][data-k="8"]'); await idle(A, 300); await A.screenshot(path=OUT + 'm_cel_troco.png'); await A.click('[data-act=lojaFechar]')
        await A.click('[data-act=inicio]'); await idle(A, 300); await A.screenshot(path=OUT + 'm_cel_inicio.png', full_page=True)
        await lesson(A); await idle(A, 300)
        check(not errs, 'sem erros de JS: %s' % errs)
        await br.close()

asyncio.run(main())
