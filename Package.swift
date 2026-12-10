// swift-tools-version: 6.0
import Foundation
import PackageDescription

let environment = ProcessInfo.processInfo.environment
let packageRoot = URL(fileURLWithPath: #filePath).deletingLastPathComponent()
let siblingRoot = packageRoot.deletingLastPathComponent()

func localPetrelPathIfAvailable() -> String? {
    guard environment["PETREL_LOCAL_INTEGRATION"] != "0" else {
        return nil
    }
    // Never resolve a sibling checkout inside SwiftPM's own `checkouts/` directory
    // or during virtual `/Package.swift` manifest evaluation for remote consumers.
    guard #filePath != "/Package.swift", siblingRoot.lastPathComponent != "checkouts" else {
        return nil
    }
    let candidates = [
        siblingRoot.appendingPathComponent("Petrel", isDirectory: true),
    ]
    for raw in candidates {
        let candidate = raw.standardizedFileURL
        let manifest = candidate.appendingPathComponent("Package.swift")
        var isDirectory: ObjCBool = false
        if FileManager.default.fileExists(atPath: candidate.path, isDirectory: &isDirectory),
           isDirectory.boolValue,
           FileManager.default.fileExists(atPath: manifest.path)
        {
            return candidate.path
        }
    }
    return nil
}

let petrelDependency: Package.Dependency
if let localPetrel = localPetrelPathIfAvailable() {
    petrelDependency = .package(path: localPetrel)
} else {
    // Petrel main after 3.0.0, pinned by revision until the next Petrel release. A tagged
    // PetrelCatbird release must return to a version requirement; CI enforces that on tags.
    petrelDependency = .package(
        url: "https://github.com/joshlacal/Petrel.git",
        revision: "9b1e1e16025ab040af34f34dbd8b2179d09dade4"
    )
}

let package = Package(
    name: "PetrelCatbird",
    platforms: [
        .iOS(.v18),
        .macOS(.v15),
    ],
    products: [
        .library(name: "PetrelCatbird", targets: ["PetrelCatbird"]),
    ],
    dependencies: [
        petrelDependency,
    ],
    targets: [
        .target(
            name: "PetrelCatbird",
            dependencies: [
                .product(name: "Petrel", package: "Petrel"),
            ],
            path: "Sources/PetrelCatbird"
        ),
        .testTarget(
            name: "PetrelCatbirdTests",
            dependencies: ["PetrelCatbird"]
        ),
    ]
)
