# Imagem principal e legenda — 2026-12-08

Layout compartilhado pelo totem e pelo modo ambiente passa a apresentar imagem
ou vídeo em largura inteira, com altura de 72% da área de conteúdo. Proporção
da imagem é preservada, sem corte. Título e corpo aparecem abaixo, menores;
páginas sem mídia mantêm tipografia de leitura. Contador superior fica oculto
na reprodução automática, que já possui contador no rodapé.

## Validação

- Build local Qt 6.11 com multimídia: concluído. CTest: 3/3 aprovados.
- Teste de imagem verifica largura, altura e legenda abaixo em 1024×640,
  640×960 e 1920×1080. Captura local inspecionada visualmente.
- PC `10.163.80.169`: compilação nativa Qt 6.10.2, multimídia habilitada;
  CTest: 3/3 aprovados. Consulta autenticada ao servidor: HTTP 200.
- Ensaio offscreen no 169 com conteúdo real: 506 frames, `READY_LOCAL`.
- Abertura imediata na sessão gráfica do 169: serviço ativo, frames confirmados
  em `READY_LOCAL` e conteúdo recebido por HTTPS. Aparência no monitor remoto
  ainda depende de conferência visual presencial.

## Instalação

Protetor deste PC atualizado, serviço ativo; binário anterior preservado como
`~/.local/share/elo-ambient/elo-client.before-image-caption`.

No 169, modo ambiente instalado e habilitado com espera de 300 segundos, sem som.
Início automático do serviço de totem permanente foi desabilitado pelo instalador.
Fontes e build desta entrega estão em `~/.local/share/elo-source-caption`.

Binário ARM64 do Pi 5 compilado em `build/client-pi5-caption/elo-client`, com
visão habilitada e multimídia desabilitada, conforme configuração do build
Pi existente. Instalação no totem físico permanece pendente: endereços históricos
`10.163.80.128` e `10.163.4.249` estavam inacessíveis. Compilação não comprova
execução nem aceitação visual no Pi físico.
