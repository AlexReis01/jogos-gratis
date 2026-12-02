# NotGames Kiko

Aplicação web responsiva para encontrar jogos, DLCs e conteúdos gratuitos por tempo limitado.

## Usar
Abra o site publicado no navegador. No computador, use normalmente. No iPhone, abra pelo Safari, toque em **Compartilhar** e escolha **Adicionar à Tela de Início**.

O botão **Instalar app** mostra as instruções no iPhone e usa a instalação nativa quando o navegador oferece essa opção.

## PWA e funcionamento offline
- Manifesto para instalação como aplicativo.
- Service worker para guardar a estrutura da aplicação e permitir abrir a interface quando estiver sem conexão.
- A lista de ofertas sempre tenta ser atualizada pela rede; se estiver offline, ela não é apresentada como atualizada.
- Preferências de ofertas salvas ficam no armazenamento local do navegador.

## Dados
A interface lê `data.json`, aceitando o formato legado `{ "atualizado": "...", "jogos": [] }` e o formato `{ "updated_at": "...", "offers": [] }`.

## Desenvolvimento
A interface está em HTML, CSS e JavaScript sem dependências de build. O projeto está em evolução; integrações adicionais, coleta ampliada de fontes e testes automatizados ainda serão implementados.
