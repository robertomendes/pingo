-- Pingo — mundo do Pingo (pingos, loja, casa e cofrinho).
-- Os pingos são de mentirinha: não há compra com dinheiro de verdade.
-- Rode depois de schema.sql. Pode rodar de novo sem problema.
--
-- licoes.pingos: quantos pingos a lição rendeu (fica gravado; mudar a regra não mexe no passado).
-- criancas.mundo: {"v":1,"ev":[...]} com os eventos da criança (compra, guarda, tira, veste,
-- meta, presente, bonus). O app só acrescenta eventos e junta os de outros aparelhos;
-- saldo, itens e rendimento do cofrinho são recalculados a partir deles.

alter table public.licoes add column if not exists pingos int;
alter table public.licoes drop constraint if exists licoes_pingos_check;
alter table public.licoes add constraint licoes_pingos_check check (pingos is null or pingos between 0 and 500);

alter table public.criancas add column if not exists mundo jsonb not null default '{}'::jsonb;
alter table public.criancas drop constraint if exists criancas_mundo_check;
alter table public.criancas add constraint criancas_mundo_check check (jsonb_typeof(mundo) = 'object' and pg_column_size(mundo) < 400000);
