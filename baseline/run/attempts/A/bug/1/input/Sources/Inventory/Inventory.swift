struct Item: Equatable {
    let id: String
    let title: String
    let room: String
    let archived: Bool
}

func visibleItems(_ items: [Item], in room: String?) -> [Item] {
    var seen = Set<String>()
    return items.filter { item in
        !item.archived && (room == nil || item.room == room) && seen.insert(item.title).inserted
    }
}
