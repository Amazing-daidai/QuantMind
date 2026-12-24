import { readFileSync } from 'node:fs'
import ts from 'typescript'

// 由 TypeScript 解析语法边界，行数规则集中在 Python 中。
function functions(path) {
  const source = ts.createSourceFile(path, readFileSync(path, 'utf8'), ts.ScriptTarget.Latest, true)
  const line = pos => source.getLineAndCharacterOfPosition(pos).line + 1
  const spans = []
  function visit(node) {
    if (ts.isFunctionLike(node) && node.body) {
      const parent = node.parent
      const name = node.name?.getText(source) ?? parent.name?.getText(source) ?? '<anonymous>'
      const component = path.endsWith('.tsx') && /^[A-Z]/.test(name) && !ts.isMethodDeclaration(node)
      spans.push([name, line(node.getStart(source)), line(node.end - 1), component])
    }
    ts.forEachChild(node, visit)
  }
  visit(source)
  return spans
}

const paths = JSON.parse(readFileSync(0, 'utf8'))
console.log(JSON.stringify(Object.fromEntries(paths.map(path => [path, functions(path)]))))
