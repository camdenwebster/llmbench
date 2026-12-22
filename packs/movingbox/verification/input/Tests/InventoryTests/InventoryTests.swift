import XCTest
@testable import Inventory

final class InventoryTests: XCTestCase {
    func testSingles() {
        XCTAssertEqual(totalUnits([1, 1]), 2)
    }
}
