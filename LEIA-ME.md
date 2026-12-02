# Jogos Grátis: site sem anúncios + avisos no iPhone

- **Site:** lista todos os jogos grátis agora (Steam, Epic, GOG, Ubisoft,
  itch.io, consoles e mais), com filtro por plataforma. Sem anúncios, sem
  rastreadores. A página recarrega os dados sozinha a cada 5 minutos.
- **Dados:** o GitHub roda o script a cada 30 minutos, consulta a GamerPower e
  atualiza o `data.json` que o site lê.
- **Avisos:** quando surge um jogo novo, chega uma notificação no iPhone pelo
  app **ntfy**. Tocar nela abre o link para resgatar.

Tudo gratuito: GitHub (repositório e Pages) + ntfy + GamerPower.

## Configuração (uns 15 minutos)

1. **iPhone:** instale o app **ntfy** (App Store), toque em "+" e assine um
   tópico com nome secreto e difícil de adivinhar, ex.: `jogos-fulano-83921`.
2. **GitHub:** crie uma conta e um repositório **público** (o GitHub Pages
   gratuito exige isso). Envie todos os arquivos desta pasta, mantendo
   `.github/workflows/jogos-gratis.yml` no mesmo caminho.
3. **Segredo:** no repositório, Settings > Secrets and variables > Actions >
   New repository secret. Nome `NTFY_TOPIC`, valor = o tópico do passo 1.
   (Como o repositório é público, não escreva o tópico no `config.json`.)
4. **Rodar:** aba Actions > "Jogos grátis" > Run workflow. Na primeira vez ele
   só monta a lista, sem mandar avisos; dali em diante avisa só as novidades.
5. **Site:** Settings > Pages > Source "Deploy from a branch" > branch `main`,
   pasta `/ (root)`. O endereço aparece ali em alguns minutos.
6. **iPhone:** abra o endereço no Safari > Compartilhar > "Adicionar à Tela de
   Início". Vira um ícone, como um app.

## Ajustes
- Plataformas: edite `plataformas` no `config.json`. Opções da GamerPower:
  `steam`, `epic-games-store`, `gog`, `ubisoft`, `itchio`, `ps4`, `ps5`,
  `xbox-one`, `xbox-series-xs`, `switch`, `android`, `ios`, `battlenet`.
- Tipos: `game`, `loot` (itens dentro de jogos) e/ou `beta`.
- Para teste de notificação: `python notificar_jogos.py --teste`.

Dados fornecidos por GamerPower.com (a atribuição é exigida pelo serviço).
