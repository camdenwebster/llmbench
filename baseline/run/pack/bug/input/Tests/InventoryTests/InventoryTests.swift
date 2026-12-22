import XCTest
@testable import Inventory

final class InventoryTests: XCTestCase {
    func testVisibilityAndOrder() {
        let desk = Item(id: "3", title: "Desk", room: "Office", archived: false)
        let bowl = Item(id: "2", title: "Bowl", room: "Kitchen", archived: false)
        let pen = Item(id: "1", title: "Pen", room: "Office", archived: true)
        let records = [desk, bowl, pen, desk]
        XCTAssertEqual(visibleItems(records, in: nil), [desk, bowl])
        XCTAssertEqual(visibleItems(records, in: "Office"), [desk])
        XCTAssertEqual(visibleItems(records, in: "Hall"), [])
        XCTAssertEqual(visibleItems([], in: nil), [])
    }
}
