-- Função mínima para o "ping" diário (.github/workflows/manter-ativo.yml).
-- Faz o Postgres responder uma consulta por dia, para o plano grátis do Supabase
-- não pausar o projeto por inatividade. Não lê nenhuma tabela nem dado de usuário.
create or replace function public.ping()
returns timestamptz
language sql
stable
security invoker
set search_path = ''
as $$ select now() $$;

revoke all on function public.ping() from public;
grant execute on function public.ping() to anon, authenticated;
