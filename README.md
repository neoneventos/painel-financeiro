# Painel Financeiro de Eventos — Neon 2026

Painel web (computador e celular) que lê a planilha **Controle Financeiro Eventos 2026_v03**, que fica no OneDrive da Neon, e mostra resultado, margem, despesas por categoria, pendências, leads e pontos de atenção.

A planilha nunca é alterada: o GitHub só **baixa e lê** o arquivo.

## Como atualiza

- **Sozinho, a cada 10 minutos:** o GitHub baixa a planilha, recalcula os números e publica o painel. A data e a hora da última leitura aparecem no topo.
- **Na hora:** aba **Actions** → **Atualizar painel** → **Run workflow**. Em 1 a 2 minutos o painel mostra a planilha atual.
- **No próprio painel:** com a página aberta, ela busca a versão mais recente sozinha a cada 5 minutos.
- **Ao mudar o código** (push na `main`), o painel é publicado de novo.

## Configuração (uma vez só)

1. **Link de leitura da planilha.** No OneDrive, abra o menu **Compartilhar** da planilha, escolha **Qualquer pessoa com o link** com a permissão **Pode exibir** (nunca "Pode editar") e copie o link.
2. **Guardar o link como segredo.** No repositório, abra **Settings → Secrets and variables → Actions → New repository secret**, com o nome `PLANILHA_URL` e o link copiado como valor. O segredo não aparece para quem abre o painel.
3. **Ligar o site.** Abra **Settings → Pages → Build and deployment → Source: GitHub Actions**.
4. **Primeira publicação.** Abra **Actions → Atualizar painel → Run workflow**. O endereço do painel aparece no fim da execução e em **Settings → Pages**.

Se a execução falhar com "O arquivo baixado não é uma planilha do Excel", o link pede login. Confira se o link é do tipo "Qualquer pessoa com o link". Em contas empresariais, o administrador do Microsoft 365 pode ter bloqueado esse tipo de link.

## Arquivos

| Caminho | O que é |
|---|---|
| `site/` | A página (também instalável como app no celular: `manifest.webmanifest`, `sw.js`, ícones; `og.jpg` é o cartão do WhatsApp): `index.html`, estilos, `calc.js` (cálculos), `draw.js` e `mes.js` (gráficos e tabelas), `dash.js` (carrega os dados e redesenha a tela) |
| `scripts/gerar_dados.py` | Lê a aba **Base Lançamentos** e gera `data/lancamentos.json` |
| `.github/workflows/atualizar-painel.yml` | Automação: baixar, gerar, publicar |

Os dados gerados **não ficam guardados no repositório**: eles são montados a cada execução e vão direto para o site publicado.

## Aviso de privacidade

O site é público para quem tiver o endereço. Ele mostra o financeiro dos eventos, os nomes dos leads e as descrições das pendências. Compartilhe o endereço só com quem deve ver esses dados.
