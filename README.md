# NotGames Kiko

Central de ofertas temporariamente gratuitas para jogos, DLCs, itens e conteúdos digitais.

## Estado atual
Primeira base visual e funcional:
- Interface responsiva em português, tema escuro e identidade roxa.
- Leitura de ofertas de `data.json`, mantendo compatibilidade com o formato legado `{ atualizado, jogos: [] }`.
- Busca, filtros por plataforma e categoria.
- Lista pessoal de ofertas salvas no dispositivo.
- Atualização manual e automática, estados de carregamento, vazio e erro.
- Links externos com proteções básicas.

## Desenvolvimento
O projeto antigo permanece preservado na branch `main`. O novo trabalho está isolado em `notgames-kiko`.

## Próximas etapas
1. Auditar e corrigir coleta de dados, validade e datas de expiração.
2. Ampliar fontes para lojas e plataformas oficiais.
3. Adicionar preferências e notificações sem duplicidade, incluindo alertas de encerramento.
4. Criar testes automatizados para normalização, filtros, expiração e deduplicação.
5. Refinar instalação PWA e criar ícones próprios.

## Importante
A interface exibe somente registros recebidos em `data.json`. Fontes adicionais e notificações novas ainda não foram implementadas nesta etapa.
