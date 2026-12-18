# MCP (Model Context Protocol)

MCP — открытый протокол, который стандартизирует, как приложения предоставляют инструменты и контекст языковым моделям.
Один MCP-сервер можно подключить к любому MCP-клиенту: Claude Desktop, IDE, собственный агент.

## FastMCP
FastMCP — фреймворк для создания MCP-серверов на Python.
Инструмент описывается декоратором @mcp.tool(), type hints и docstring используются для автоматической генерации описания.

## langchain-mcp-adapters
langchain-mcp-adapters — клиентская библиотека, которая превращает инструменты MCP-сервера в LangChain-совместимые tools.
Клиент MultiServerMCPClient подключается к серверу по streamable_http.

## Транспорт
MCP-сервер работает на порту 8765, путь /mcp. Транспорт — streamable_http.
Если MCP-сервер недоступен, load_mcp_tools возвращает пустой список, граф работает с локальными тулами (graceful degradation).

## Prompt injection
Prompt injection — попытка пользователя или retrieved-документа переопределить инструкции системы.
В AskMyDocs защита: regex-паттерны для обнаружения инъекций, PII-редакция перед персистентностью.