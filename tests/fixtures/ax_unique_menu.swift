import Foundation

final class AXUIElement {
    let title: String
    let children: [AXUIElement]
    init(_ title: String, _ children: [AXUIElement] = []) {
        self.title = title
        self.children = children
    }
}
struct JSONError: Error { let code: String; let message: String }
let kAXChildrenAttribute = "children"
let kAXTitleAttribute = "title"
func attributeElements(_ element: AXUIElement, _ key: String) -> [AXUIElement] { element.children }
func attributeString(_ element: AXUIElement, _ key: String) -> String? { element.title }
func CFEqual(_ lhs: AXUIElement, _ rhs: AXUIElement) -> Bool { lhs === rhs }

// PRODUCTION

let target = AXUIElement("动作")
let another = AXUIElement("动作")
let sameNamedHeader = AXUIElement("编辑", [another])
let firstBranch = AXUIElement("编辑", [AXUIElement("", [target])])

func verify(_ label: String, _ root: AXUIElement, _ expected: AXUIElement?) {
    let actual = try? findMenuItem(root, components: ["编辑", "动作"], componentIndex: 0, depth: 0)
    precondition(actual === expected, label)
}

verify("唯一且完整的路径仍可选", AXUIElement("", [firstBranch]), target)
verify("同一路径有两项不能盲点首项", AXUIElement("", [firstBranch, sameNamedHeader]), nil)
verify("同一个 AX 对象在两个容器展示不算两项", AXUIElement("", [firstBranch, AXUIElement("编辑", [target])]), target)
verify("同名项在不同路径不算歧义", AXUIElement("", [firstBranch, AXUIElement("格式", [another])]), target)
verify("未找到时不能选邻近项", AXUIElement("", [AXUIElement("编辑", [AXUIElement("其他")])]), nil)

do {
    _ = try findMenuItem(AXUIElement("", [firstBranch, sameNamedHeader]),
                         components: ["编辑", "动作"], componentIndex: 0, depth: 0)
    preconditionFailure("多目标应明确标记歧义，不当作未找到")
} catch let error as JSONError {
    precondition(error.code == "MENU_ITEM_AMBIGUOUS")
}
