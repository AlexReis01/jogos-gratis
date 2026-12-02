# NotGames Kiko

Central de ofertas temporariamente grátis para jogos, DLCs, itens e betas.

## O que já está preparado

- Interface responsiva em português, com tema gamer escuro.
- Busca, filtros por tipo/plataforma e lista de favoritos no navegador.
- PWA instalável em navegadores compatíveis e instruções para iPhone.
- Atualização automática do catálogo a cada 30 minutos pelo GitHub Actions.
- Validação de links e datas antes de publicar uma oferta.
- Testes automatizados para impedir links quebrados, ofertas expiradas e respostas inválidas.
- Notificações ntfy sem repetir o mesmo ID de oferta.
- O catálogo anterior é preservado se a fonte falhar ou retornar dados inválidos/vazios.

## Fonte e atribuição

O catálogo atual usa a API pública GamerPower: https://www.gamerpower.com/api-read.
A API é gratuita e pede um link de atribuição para GamerPower.com. O app mantém essa atribuição no rodapé e nos dados das ofertas.

A API agrega ofertas de várias plataformas; nem todas as lojas possuem uma API pública uniforme para promoções temporárias. Integrações oficiais adicionais serão adicionadas somente quando houver uma fonte estável e permitida.

## Configuração das notificações (opcional)

O catálogo pode ser atualizado mesmo sem configurar notificações. Para receber alertas no celular, abra **Settings → Secrets and variables → Actions** e crie o segredo `NTFY_TOPIC` com o nome secreto do tópico que você assinou no app ntfy. Não coloque esse valor em arquivos públicos. Sem esse segredo, as ofertas continuam sendo coletadas e publicadas, mas os avisos ficam desativados.

## Rodar localmente

```bash
python -m unittest discover -s tests -v
python notificar_jogos.py
```

Para testar a notificação: `python notificar_jogos.py --teste`.

## Formato de `data.json`

O arquivo contém `atualizado` e `jogos`. Cada oferta possui ID, título, preço original quando informado, plataformas, fim da oferta, imagem, link de resgate e tipo.

## Publicação

A branch de desenvolvimento é `notgames-kiko`. A branch principal `main` permanece preservada até a conclusão dos testes e da revisão.
