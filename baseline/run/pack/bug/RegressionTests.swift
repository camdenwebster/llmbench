import XCTest
@testable import Inventory

final class RegressionTests: XCTestCase {
    func testSharedTitle() {
        let first = Item(id: "z", title: "Box", room: "Hall", archived: false)
        let second = Item(id: "a", title: "Box", room: "Hall", archived: false)
        let third = Item(id: "c", title: "Box", room: "Loft", archived: false)
        let updated = Item(id: "z", title: "Crate", room: "Hall", archived: false)
        let records = [first, third, second, updated, second]
        XCTAssertEqual(visibleItems(records, in: "Hall"), [first, second])
        XCTAssertEqual(visibleItems(records, in: nil), [first, third, second])
    }
}
