# Laser Font Preview

[Português](#português) | [简体中文](#中文介绍) | [Desenvolvimento / 开发](#desenvolvimento--开发)

## Português

Aplicativo desktop para visualizar e comparar fontes utilizadas em gravações a laser. Permite digitar um nome uma única vez e visualizar o mesmo texto em diversas fontes, organizadas em uma grade compacta.

Desenvolvido para facilitar a escolha de fontes no atendimento ao cliente e agilizar o fluxo de trabalho com softwares de gravação, como o EzCad2.

## Funcionalidades

- Visualização simultânea de fontes em uma grade de 4 colunas por padrão.
- Configuração de 2 a 6 colunas ou ajuste automático.
- Atualização das prévias ao digitar.
- Ajuste do tamanho do texto, com redução automática para manter o nome em uma linha.
- Importação de arquivos `.ttf` e `.otf`, individualmente ou por pasta, incluindo subpastas.
- Detecção de arquivos duplicados e avisos sobre fontes incompatíveis ou caracteres ausentes.
- Marcação e filtragem de fontes favoritas.
- Ordenação alfabética ou por favoritas primeiro.
- Prévia ampliada com duplo clique.
- Cópia do texto para a área de transferência.
- Salvamento local das preferências.
- Funcionamento offline e distribuição portátil no Windows.

## Download

O executável `FontPreview.exe` será disponibilizado na aba **Releases** deste repositório.

Quando a primeira versão estiver disponível, basta baixar o executável, colocá-lo em uma pasta com permissão de escrita e abri-lo. Não é necessário baixar o código-fonte, instalar Python ou instalar dependências.

## Como utilizar

1. Abra o aplicativo.
2. No menu **Fontes**, selecione **Adicionar arquivos…** ou **Importar pasta…**.
3. Digite o nome que será gravado.
4. Compare as fontes na grade e ajuste o tamanho ou o número de colunas, se necessário.
5. Clique na estrela de uma fonte para adicioná-la às favoritas.
6. Dê um duplo clique em um cartão para abrir a prévia ampliada. Pressione `Esc` para fechá-la.
7. Utilize **Copiar nome** para copiar o texto e continuar o trabalho no software de gravação.

## Portabilidade e atualização

Para transferir a coleção e as preferências para outro computador, mantenha os seguintes itens na mesma pasta:

```text
FontPreview.exe
Fontes/
config.json
```

Para atualizar o aplicativo, substitua somente o executável, mantendo a coleção e as preferências.

## Compatibilidade com o EzCad2

O aplicativo funciona como um visualizador de fontes, não como um software de gravação. A importação de fontes no Laser Font Preview não as instala automaticamente no Windows nem garante sua disponibilidade no EzCad2.

Para realizar a gravação, copie o texto e selecione a fonte correspondente no software de gravação.

---

## 中文介绍

Laser Font Preview 是一款用于激光雕刻的桌面字体预览工具。只需输入一次姓名或文字，即可在紧凑的网格中同时查看多种字体的显示效果，方便客户挑选字体，并提高使用 EzCad2 等雕刻软件时的工作效率。

### 主要功能

- 默认以 4 列网格同时预览多种字体，支持 2 至 6 列及自动布局。
- 输入文字时实时更新预览。
- 支持调整预览字号，长文字自动缩小以保持单行显示。
- 支持导入单个或多个 `.ttf`、`.otf` 字体文件，也可以导入整个文件夹及其子文件夹。
- 自动识别重复字体文件，并提示不兼容的字体或缺失的字符。
- 支持收藏字体、筛选收藏及按字母顺序或收藏优先排序。
- 双击字体卡片可放大预览，按 `Esc` 关闭。
- 支持将输入的文字复制到剪贴板。
- 自动保存本地设置和收藏记录。
- 支持 Windows 离线运行，无需安装即可使用打包后的程序。

### 下载

Windows 可执行文件 `FontPreview.exe` 将在本仓库的 **Releases** 页面发布。

首个版本发布后，只需下载可执行文件，将其放在具有写入权限的文件夹中，然后双击运行。无需下载源代码、安装 Python 或其他依赖。

### 使用方法

1. 打开程序。
2. 在 **Fontes（字体）** 菜单中选择 **Adicionar arquivos…（添加文件）** 或 **Importar pasta…（导入文件夹）**。
3. 输入需要雕刻的姓名或文字。
4. 比较不同字体，根据需要调整字号或列数。
5. 点击星标收藏喜欢的字体，双击卡片查看放大效果。
6. 点击 **Copiar nome（复制姓名）**，将文字粘贴到雕刻软件中，并选择对应的字体。

### 便携使用与更新

将 `FontPreview.exe`、`Fontes/` 文件夹和 `config.json` 放在同一目录下，即可将程序、字体库和设置一起转移到其他电脑。更新程序时，只需替换可执行文件，保留字体库和设置文件即可。

### EzCad2 兼容性

本程序仅用于字体预览，不直接控制激光雕刻设备。导入字体不会自动将其安装到 Windows，也不保证该字体可以在 EzCad2 中使用。

目前项目处于初始开发阶段，正式使用前仍需在实际雕刻电脑上测试兼容性及特定字体的显示效果。

---

## Desenvolvimento / 开发

Seção opcional destinada exclusivamente a desenvolvedores. Para utilizar o aplicativo, basta o executável disponibilizado nas Releases quando publicado.

本节仅供开发人员参考。普通用户无需执行以下命令。

- Python
- PySide6 (Qt)
- PyInstaller
- JSON (preferências locais / 本地设置)

### Instalação e execução / 安装与运行

**安装与运行**：开发电脑需要安装 Python（推荐 3.10）。在项目根目录中执行以下命令，创建虚拟环境、安装依赖并启动程序。

É necessário ter o Python instalado no computador de desenvolvimento. Recomenda-se Python 3.12.

Na raiz do projeto, execute:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install PySide6-Essentials pyinstaller
.\.venv\Scripts\python.exe app.py
```

### Gerar o executável / 打包可执行文件

**打包 Windows 可执行文件**：在项目根目录执行以下命令。生成的程序位于 `dist/FontPreview.exe`，目标电脑无需安装 Python 或 PySide6，只需将程序复制到具有写入权限的目录即可。

No Windows, execute na raiz do projeto:

```powershell
.\.venv\Scripts\python.exe -m PyInstaller --onefile --windowed --name FontPreview app.py
```

O executável será gerado em:

```text
dist/FontPreview.exe
```

O computador de destino não precisa ter Python nem PySide6 instalados. Basta copiar o executável para uma pasta com permissão de escrita.
