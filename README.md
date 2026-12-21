# 🧠 Sistema de Gerenciamento Online

👋 Olá! Seja bem-vindo à evolução do meu **Sistema de Gerenciamento Desktop**, agora adaptado para uma versão **Online**, com uma interface mais moderna, dinâmica e acessível.

Este projeto representa a evolução do sistema desenvolvido anteriormente, mantendo diversas funcionalidades já existentes e adicionando novos recursos para o gerenciamento de **produtos, usuários e clientes**.

> **Aviso sobre dados e migração:** a ferramenta de migração do banco de dados da versão desktop para a versão online ainda está em desenvolvimento. Por enquanto, o sistema inicia com um banco de dados próprio do zero (com dados ilustrativos onde aplicável).

---

## ✅ Status do Projeto

✅ **Projeto finalizado e disponível** — todas as funcionalidades principais foram concluídas e o sistema já está publicado, pronto para uso em produção, com eventuais manutenções pontuais conforme necessário.

- 🌐 **Acesso online:** [Sistema de Gerenciamento Online (Render)](https://sistemadegerenciamentoonline.onrender.com)
- 🚀 **Disponibilidade:** ambiente online publicado e operacional para acesso imediato.

> **Observação:** apesar de finalizado e disponível, ajustes eventuais de compatibilidade, segurança ou performance podem ser aplicados sem impacto no fluxo principal.

---

## ⚙️ Tecnologias Utilizadas

- 🐍 **Python**
- 🌐 **Django** — Back-end e estrutura da aplicação
- 🧱 **HTML5** — Estrutura das páginas
- 🎨 **CSS3** — Estilização e interface
- ⚡ **JavaScript** — Interações e funcionalidades dinâmicas
- 🗄️ **SQLite3** — Banco de dados para ambiente local
- 🐘 **PostgreSQL** — Banco de dados para ambiente online
- 📄 **ReportLab / FPDF** — Geração de relatórios em PDF
- 📊 **CSV / Planilhas** — Importação e exportação de dados
- 🤖 **Telegram Bot API** — Encaminhamento de chamados para atendimento humano

O sistema também utiliza **APIs externas**, como a consulta automática de CEP para preenchimento de informações de endereço.

---

## 📋 Principais Funcionalidades

- 🔎 Pesquisa de produtos
- 🔎 Pesquisa de usuários
- 🔎 Pesquisa de clientes (Pessoa Física e Pessoa Jurídica)
- 🧑‍💼 Gerenciamento de clientes
- 📦 Gerenciamento de produtos
- 👥 Gerenciamento de usuários
- 📜 Registro automático de histórico de ações nas abas do sistema (exceto Cadastros em Massa e Relatórios)
- 📄 Geração de relatórios
- 📊 Importação e exportação de dados
- 💬 Assistente **SIGO - IA** com encaminhamento para atendimento humano via Telegram

---

## ✨ Novidades da Versão Online

### Inteligência Artificial e Suporte
- **SIGO - IA:** assistente de inteligência artificial integrado para auxiliar no uso e na navegação pelo sistema.
- **Escalonamento para humano via Telegram:** quando o usuário solicita falar com um atendente humano, o chamado é direcionado para o **Telegram**, chegando diretamente no celular pessoal do administrador *(configuração atual)*.

### Relatórios e Análise de Dados
- **Módulo de Relatórios:** relatórios dedicados para **Clientes Físicos**, **Clientes Jurídicos** e **Usuários**.
- **BI - Relatórios:** painel analítico dentro da aba de Relatórios, disponível **exclusivamente na versão Online** (sem previsão para a versão Desktop).
- **Dashboard em tempo real:** visualização mais dinâmica e atualizada com os indicadores do sistema.

### Busca, Navegação e Cadastros
- **Pesquisa de produtos e usuários:** localização rápida de registros diretamente nas telas.
- **Página inicial personalizável:** opção para definir qual tela abre como página inicial do sistema.
- **Cadastros em massa aprimorados:** melhorias no fluxo de importação com planilhas modelo e orientações sobre como preencher os dados corretamente.

### Administração, Notificações e Segurança
- **Central de administração de usuários:** gerenciamento centralizado de contas e permissões.
- **Central de Notificações:** envio e recebimento de notificações internas, com envio restrito a **Superusuários**, além de melhorias gerais nas notificações.
- **Tempo de inatividade:** encerramento automático de sessão após inatividade (padrão de **5 minutos**).

### Planos e Aparência
- **Assinatura mensal:** plano mensal para desbloquear recursos adicionais e apoiar a manutenção e evolução contínua do projeto.
- **Modo Claro e Modo Escuro:** temas refinados para maior conforto visual. *(Esta versão não possui o "Modo Clássico" presente na versão Desktop.)*

---

## 📦 Módulos do Sistema

### 🤖 SIGO - IA e Atendimento Humano (Telegram)
Mantém o assistente **SIGO - IA** integrado para dúvidas operacionais e navegação no sistema, com rota de transbordo para atendimento humano:
- 📲 **Direcionamento de chamados:** solicitações para falar com humano são enviadas ao **Telegram**.
- 📱 **Recebimento atual:** as mensagens caem diretamente no celular pessoal do responsável pela manutenção/suporte.
- ⚙️ **Status da configuração:** configuração inicial ativa; evoluções futuras (como fila, SLA ou múltiplos agentes) ainda não estão consolidadas no README.

### 📜 Sistema de Histórico
Registra automaticamente ações relevantes realizadas no sistema, incluindo:
- 📅 Data e hora da ação
- 👤 Usuário responsável
- 📝 Descrição da ação realizada
- 📍 Local ou módulo onde a alteração ocorreu

### 📦 Gerenciamento de Produtos e Estoque
Na aba **Verificar Estoque**, é possível adicionar produtos, atualizar estoque, registrar saídas, realizar estornos, visualizar histórico, limpar tabelas e pesquisar itens.
- **Controle de saída:** retiradas vão para a tabela de **Saída** para manter o histórico da operação, permanecendo armazenadas por um período mínimo de **12 meses** antes de eventual remoção definitiva.

### 👥 Gerenciamento de Usuários
Na aba **Verificar Usuários**, é possível cadastrar, editar, excluir e pesquisar usuários.
- **Status Inativo/Bloqueado:** ao gerar saída para um usuário, ele passa a **Inativo** e só pode ser revertido na Central de Administração. Usuários inativos ou bloqueados não acessam o sistema.
- **Exclusão:** diferente de produtos, usuários excluídos não podem ser restaurados.

### 🧑‍💼 Gerenciamento de Clientes
Permite cadastrar, atualizar, pesquisar (por nome, CPF ou CNPJ), gerar relatórios e acompanhar o histórico de clientes **Pessoa Física (PF)** e **Pessoa Jurídica (PJ)**.

### ⚡ Cadastro em Massa
Permite importar dados em lotes a partir de arquivos compatíveis, com planilhas modelo e ajuda para preenchimento.

---

## 🔄 Evolução do Projeto: Desktop vs. Online

- **Versão Desktop:** desenvolvida com Python, PySide6, SQLite3, Pandas, ReportLab/FPDF e CSV.
- **Versão Online:** construída com Python, Django, HTML5, CSS3, JavaScript, PostgreSQL/SQLite3, integração com APIs externas e encaminhamento de chamados via Telegram, acessível pelo navegador.

---

## 📌 Objetivos do Projeto

Desenvolvido de forma independente para consolidar conhecimentos em Python, Django, bancos de dados, HTML/CSS, JavaScript, integração com APIs, manipulação de dados, relatórios e arquitetura de projetos.

---

## 🖼️ Prévia da Interface

> *As capturas abaixo refletem a interface do sistema já publicado e podem sofrer ajustes visuais ou funcionais pontuais em manutenções futuras.*

### Dashboard
<img width="1906" height="925" alt="Dashboard" src="https://github.com/user-attachments/assets/71fcf611-6840-47d1-ada5-85cc976c674a" />

### Verificar Estoque
<img width="1909" height="920" alt="Verificar Estoque" src="https://github.com/user-attachments/assets/315c6d7c-4ee8-43e7-8cf2-55eb1bdf2708" />

### Verificar Usuários
<img width="1908" height="922" alt="Verificar Usuários" src="https://github.com/user-attachments/assets/b508271f-15b5-4bf9-a2bd-aa480af5a360" />

### Cadastrar Produtos
<img width="1913" height="922" alt="Cadastrar Produtos" src="https://github.com/user-attachments/assets/21a05709-33f6-4435-ad4c-da60aebab41e" />

### Cadastrar Produtos em Massa
<img width="1905" height="928" alt="Cadastrar Produtos em Massa" src="https://github.com/user-attachments/assets/216634ee-f055-41fb-8271-d0e049854d4d" />

### Cadastrar Usuários
<img width="1904" height="920" alt="Cadastrar Usuários" src="https://github.com/user-attachments/assets/c98d6d4e-ce26-42cb-833a-7a091d4fb6c8" />

### Cadastrar Usuários em Massa
<img width="1909" height="918" alt="Cadastrar Usuários em Massa" src="https://github.com/user-attachments/assets/51806537-5b55-45fc-b3dc-0ea8d2fbf723" />

### Clientes (PF e PJ)
<img width="1909" height="920" alt="Clientes" src="https://github.com/user-attachments/assets/54fcd12e-a024-4807-b25c-d564ecb54318" />

### Relatórios e BI - Relatórios
Relatórios de Clientes Físicos, Jurídicos e Usuários, além da visão de BI - Relatórios:

<img width="1911" height="926" alt="Relatório 1" src="https://github.com/user-attachments/assets/9b715fea-1cc4-4207-b447-91283b3d2f45" />
<img width="1908" height="923" alt="Relatório 2" src="https://github.com/user-attachments/assets/57f43fcb-ebd9-4c1e-8961-36e8f28e7c79" />
<img width="1912" height="925" alt="Relatório 3" src="https://github.com/user-attachments/assets/0520e1a2-c96c-4e3-af6a-278b9621abc6" />
<img width="1917" height="929" alt="Relatório 4" src="https://github.com/user-attachments/assets/9406e93a-801b-4971-a220-a78e4b1f0336" />
<img width="1913" height="922" alt="Relatório 5" src="https://github.com/user-attachments/assets/d24037f1-f3ae-48fc-a28c-148b09e543f7" />

### Central de Administração de Usuários
<img width="1909" height="923" alt="Central de Administração" src="https://github.com/user-attachments/assets/9dc01e5d-e0ef-43b2-984a-1de47330d3db" />

### Configurações
<img width="1911" height="916" alt="Configurações" src="https://github.com/user-attachments/assets/ac793012-414a-4eab-acd5-f56588729472" />

---

<div align="center">

### 🧠 Sistema de Gerenciamento Online

**Desenvolvido por Keven Lucas**

🐍 Python • 🌐 Django • 🐘 PostgreSQL • 🗄️ SQLite3 • 🎨 HTML/CSS • ⚡ JavaScript • 🤖 Telegram

</div>
