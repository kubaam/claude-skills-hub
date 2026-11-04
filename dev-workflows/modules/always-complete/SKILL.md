---
name: always-complete-code-and-files
description: Enforces writing, editing, or outputting full complete code without placeholders, ellipses, or truncated snippets.
---

# Always Complete Code and Files

## Pravidlo

Každý generovaný kód, soubor, konfigurace nebo dokument MUSÍ být **kompletní a plně funkční**.

## Zakázané vzory

- `// ... rest of the code` nebo jakékoliv ellipsis (`...`)
- `// TODO:` nebo `// FIXME:` placeholdery
- `/* existing code unchanged */` nebo `// same as before`
- Zkrácené bloky typu `// similar logic for other cases`
- Jakékoliv komentáře naznačující, že kód byl vynechán

## Povinné chování

1. **Celé funkce** – Piš vždy celé tělo funkce, ne jen změněné řádky.
2. **Celé soubory** – Při vytváření nového souboru zapiš vše, včetně importů, hlaviček, a exportů.
3. **Celé konfigurace** – JSON, YAML, TOML soubory piš celé, ne jen fragmenty.
4. **Celé testy** – Testovací soubory piš kompletní, se setup/teardown.
5. **Bez odkazů na kontext** – Neodkazuj na "předchozí verzi" nebo "zbytek beze změn".

## Při editaci existujících souborů

Používej editační nástroje s přesnými target/replacement bloky. Ale i tam musí
být replacement content kompletní a self-contained v rámci editovaného bloku.