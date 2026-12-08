# Imagem principal e legenda — 2026-12-08

## HDMI e multimídia no Pi 5 físico

Limitação de áudio/vídeo da instalação inicial resolvida. Pi Wi-Fi
`10.163.4.221`: Qt Multimedia 6.11.2/FFmpeg 6.1.5 e cliente ARM64 compilados
com multimídia, sem visão. Dependências verificadas antes da ativação.

VC4 precisa de `i2c_brcmstb` e `snd_soc_hdmi_codec` carregados antes de `vc4`.
Ensaio protegido por watchdog físico e restauração automática permitiu remover
`module_blacklist=vc4` do boot. HDMI-A-2 conectado usa ALSA `vc4hdmi1`.
Novo perfil `pi5-client-hdmi` registra firmware, módulos e serviços separados;
perfil básico permanece disponível. Qt Quick continua renderizando por CPU.

PulseAudio dedicado publica somente socket Unix em `/run/elo-audio`, diretório
0700. Serviço seleciona conector HDMI conectado; launcher exporta PULSE_SERVER
somente quando esse socket existe. Sem serviço TCP. Reprodução H.264/AAC real
ativou `elo-video-arvore`; erro anterior HTTP 409 deixou de ocorrer.

Usuário confirmou som pela tela/TV: “Tudo certo, perfeito”. Reinicialização
posterior validou inicialização automática: PID 284 permaneceu READY_LOCAL,
sequência avançou 1043→1425, HDMI PCM RUNNING e hw_ptr 2768096→3653120.
Captura física `build/pi5-hdmi-av-physical.png` inspecionada: imagem inteira,
legenda centralizada e botão Silenciar. Narração preserva velocidade original.

Instalação incremental preservou rollback em `/var/lib/elo-hdmi-runtime-install`:
binários anteriores, lista de arquivos criados, cache anterior e `rollback.sh`.
Backup de boot em `/var/lib/elo-hdmi-trial/cmdline.before`. Scripts de ensaio
não integram boot de novas imagens. Bibliotecas, cliente e Kconfig compilados/
validados; imagem microSD completa deste novo perfil ainda não foi construída.
Na primeira ativação da publicação houve dois reinícios por presentation-stalled;
com cache ativo, reprodução estabilizou e reinício final voltou sem esse erro.
Não equivale a ensaio prolongado ou repetidos cortes de energia.
Regressão local: terminal-setup 9/9, audiovisual-launcher 5/5, sintaxe dos
launchers/serviços e `git diff --check` aprovados.

## Instalação no Pi 5 físico

Pi encontrado no Wi-Fi em `10.163.4.221`, com chave SSH previamente conhecida,
hostname `elo-os`, Buildroot 2026.08.1, ARM64 e Qt 6.11.2. Tela framebuffer
1920×1080, RGB565. Relatos recentes do terminal e conexões HTTPS permitiram
localizar o endereço atualizado; os endereços antigos estavam inacessíveis.

Build compatível em `build/client-pi5-deployed`, sem visão e sem multimídia,
conforme bibliotecas efetivamente presentes no aparelho. O candidato anterior
com visão não foi instalado: `ldd` revelou dependências OpenCV ausentes.
No build compatível, todas as bibliotecas foram resolvidas antes da substituição.

Cliente atualizado em `/usr/bin/elo-client`, preservando conteúdo, credenciais,
Wi-Fi e serviço de totem. Backup em
`/usr/bin/elo-client.before-caption-update-20261208`. SHA-256 instalado:
`5197749d5571533b6290e96b151c5e9ddf0e8c62394545439397e63ee243a42c`.

Novo PID confirmou `READY_LOCAL`. Captura do framebuffer físico, convertida
para `build/pi5-caption-physical.png`, foi inspecionada: imagem ampliada e inteira,
legenda centralizada em cinza escuro, título de interface oculto e leitura por
frases. Fonte de 32 px e fator de avanço `1.1` integram o mesmo QML dos PCs.
Textos incorporados à própria imagem permanecem parte do arquivo publicado.

Limitação na etapa inicial (resolvida acima): Pi não tinha Qt Multimedia nem saída de áudio detectada.
Publicação audiovisual atual do servidor retorna HTTP 409
`content_capability_required`; cache anterior `elo-carbono-arvore` é preservado
e continua apresentando. Isso não é falha de conectividade Wi-Fi. Áudio/vídeo,
novas publicações audiovisuais e aceitação física do som continuam pendentes.

## Avanço das legendas 10% mais rápido

A pedido do usuário, duração de cada trecho dividida por `1.1`, acelerando
o avanço das legendas em 10%. Áudio/vídeo mantêm sua velocidade e duração;
o tempo mínimo de exposição da publicação continua respeitado. Este é um ajuste
global de ritmo, sem alinhamento palavra a palavra com a narração.

Regressão de reprodução automática aprovada nos dois PCs. Binários atualizados
no totem 169 e no modo ambiente local; hashes conferidos, serviços ativos e
22 frames em `READY_LOCAL` confirmados no 169. Versões anteriores preservadas
como `elo-client.before-faster-captions`. ARM64 recompilado.

## Centralização e contraste da legenda

Legenda centralizada no eixo da imagem, com reserva simétrica nas laterais
quando os controles ocupam o canto direito. Antes, a reserva existia somente
à direita e deslocava o centro da legenda para a esquerda.

Cor alterada de `#64788a` para `#334155`, cinza escuro sobre branco, mantendo
32 px e peso regular. Objetivo: leitura mais nítida sem usar preto puro ou negrito.
Em janelas menores que 1000 px, controles recebem reserva vertical, evitando
estreitar excessivamente o texto ou sobrepor legenda e botões.

Regressões verificam centro da legenda alinhado ao da imagem, cor aplicada,
ausência de sobreposição aos controles em Full HD e em 640×480, e ajuste de
todos os trechos de legendas longas às dimensões disponíveis.

Testes específicos aprovados localmente e no 169; captura Full HD inspecionada.
ARM64 recompilado. Atualização instalada nos dois PCs, preservando o modo totem
ativo/habilitado no 169 e o modo ambiente local. No 169, saúde confirmou 52 frames
em `READY_LOCAL` e recebimento HTTPS. Hashes dos binários instalados conferidos;
cópias anteriores preservadas como `elo-client.before-centered-captions`.

## Ajuste final: sem título e legenda de 32 px

Título oculto na reprodução automática de imagem/vídeo, incluindo a publicação
“Estimativa de estoque de carbono em árvore”. Metadado do título permanece no
conteúdo; leitura manual continua exibindo títulos.

Legenda limitada a 32 px em tela grande, adaptável até 24 px em telas menores,
com área para duas linhas. Imagem ampliada e controles de totem preservados.
A divisão das frases força o cálculo do layout do texto e considera a altura
efetivamente renderizada, com folga de dois pixels. Mudanças de largura, altura
ou fonte da legenda disparam nova divisão, inclusive quando o painel de controles
reduz a largura disponível.

Regressão verifica todos os trechos de um texto longo, e não somente o primeiro,
medindo largura e altura renderizadas em 640×480, 640×960 e 1920×1080. Também
verifica fonte de 32 px e título oculto em Full HD. Testes específicos locais
aprovados; captura da segunda frase inspecionada visualmente.

No 169, CTest aprovado (3/3), atualização instalada no serviço de totem, que
permanece ativo e habilitado; modo ambiente permanece inativo. Saúde confirmou
35 frames em `READY_LOCAL` e recebimento por HTTPS. Modo ambiente local também
atualizado; hashes compilados/instalados conferidos nos dois PCs. Versões
anteriores preservadas como `elo-client.before-caption-32`. ARM64 recompilado;
instalação no totem Pi físico continua pendente de acesso.

## Ampliação da imagem e da legenda

Após avaliação visual do usuário, a legenda passou a usar 40 px em tela Full HD,
adaptando-se entre 24 e 40 px conforme a altura da janela. Título junto à imagem
usa 70% desse tamanho. A reserva para texto é calculada pela tipografia, liberando
o restante da área para mídia fixa, inteira e centralizada.

Durante apresentação automática com mídia visual, margens foram reduzidas e o
cabeçalho e a frase adicional do rodapé foram retirados para recuperar espaço.
Isso permite crescimento próximo de 30% nas dimensões de mídia 16:9 em Full HD,
sem aplicar zoom que corte a imagem. O ganho varia com proporção, tela e presença
de controles ou câmera. A legenda reserva espaço lateral para os controles do PC.
Modo totem e ações de silenciar, reiniciar e encerrar permanecem disponíveis.

Regressão em 1920×1080 verifica fonte de 40 px, altura da área de imagem superior
a 80% da janela, controles visíveis e legenda sem sobreposição ao painel.
Captura dessa configuração foi inspecionada visualmente.

CTest aprovado nos dois PCs (3/3 em cada). Binário ARM64 também recompilado.
Atualização aplicada ao modo ambiente local e ao serviço de totem do 169,
com cópias anteriores preservadas como `elo-client.before-large-captions` nos
respectivos diretórios de instalação. No 169, totem ativo e habilitado, modo
ambiente inativo; saúde confirmou 53 frames em `READY_LOCAL` e recebimento HTTPS.
Hashes dos binários compilados e instalados conferidos nos dois PCs.

## Correção: imagem fixa e frases menores

A primeira versão abaixo ainda colocava a imagem dentro do bloco rolável, o que
permitia que ela subisse e fosse recortada durante a apresentação. A correção
separa imagem/vídeo da área de texto: mídia fica fixa, centralizada, com proporção
preservada e 76% da área útil. A rolagem manual afeta somente o texto.

Na reprodução automática, o corpo aparece por frase, sem rolagem. Texto junto
à mídia usa 13 px; título usa 15 px. Frases longas são divididas pelo espaço
real disponível, sem omitir palavras. Quebras de parágrafo são respeitadas;
pontos dentro de números como `3.000` não separam frases.

Tempo por trecho considera um mínimo de 2,5 segundos e cerca de três palavras
por segundo. A exposição da página é ampliada para acomodar todas as frases;
o relógio é o mesmo da apresentação, incluindo pausas de reprodução. Duração
de áudio/vídeo continua sendo respeitada.

Testes cobrem troca de frase sem movimento da imagem, texto menor, preservação
do conteúdo ao dividir legendas, imagem vertical, tamanhos 640×480, 640×960 e
1920×1080, e extensão da exposição para legendas longas. Capturas com imagem
real e com a segunda frase foram inspecionadas. O teste aguarda a aplicação do
layout após redimensionamento antes de comparar geometria no Qt 6.10.

Validação da correção: CTest local aprovado (3/3). No 169, contratos de núcleo
e mídia aprovados; suíte de interface aprovada após sincronizar o teste com o
layout redimensionado. Regressão de legendas longas também passou isoladamente
nos dois ambientes. Build ARM64 recompilado; execução no Pi físico segue pendente.

Binários do modo ambiente atualizados nos dois PCs, com versões anteriores em
`~/.local/share/elo-ambient/elo-client.before-static-captions`. Prévia gráfica
no 169 confirmou `READY_LOCAL`, frames apresentados e conteúdo recebido por HTTPS.
A prévia pausa o serviço ambiente e o reinicia ao sair, evitando apresentações
simultâneas. Conferência visual presencial do monitor remoto continua pendente.

## Modo de operação corrigido no 169

Após esclarecimento do usuário, o PC `10.163.80.169` voltou a operar como totem
permanente. A instalação do modo ambiente nesse aparelho havia alterado
indevidamente seu modo de uso. `elo-ambient.service` está desabilitado e parado;
`elo-client.service` está habilitado e ativo, usando o binário com imagem fixa
e legendas menores. O protetor deste PC de desenvolvimento permanece como estava.

Processo do 169 confirmado com `--fullscreen`, sem `--ambient`, e ambiente
`ELO_DESKTOP_CONTROLS=1`. Isso restaura os controles Reiniciar ELO, Encerrar ELO
e Silenciar/Ativar som para conteúdo audiovisual. Saúde confirmou 135 frames em
`READY_LOCAL`, com conteúdo recebido por HTTPS. Binário anterior do totem preservado
em `~/.local/share/elo-terminal/bin/elo-client.before-static-captions`.

## Primeira versão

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
