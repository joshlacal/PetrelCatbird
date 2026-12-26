plugins {
    kotlin("jvm")
    kotlin("plugin.serialization")
    id("org.jetbrains.kotlin.plugin.compose")
    `maven-publish`
}

group = "blue.catbird"
version = "0.1.0"

dependencies {
    // Sibling subproject when embedded in the Android build (include + projectDir);
    // module coordinate (substituted by includeBuild) when built standalone.
    val petrelKotlinSubproject = findProject(":petrel-kotlin")
    if (petrelKotlinSubproject != null) {
        api(petrelKotlinSubproject)
    } else {
        api("blue.catbird:petrel-kotlin:0.1.0")
    }

    implementation(kotlin("stdlib"))

    // Compose runtime (required for Compose compiler stability metadata)
    implementation("androidx.compose.runtime:runtime:1.8.3")

    // Kotlin Coroutines
    implementation("org.jetbrains.kotlinx:kotlinx-coroutines-core:1.11.0")

    // Kotlin Serialization (generated types use @Serializable)
    implementation("org.jetbrains.kotlinx:kotlinx-serialization-json:1.13.0")
    implementation("org.jetbrains.kotlinx:kotlinx-serialization-cbor:1.13.0")

    // Ktor client (generated endpoints go through petrel-kotlin's NetworkService)
    implementation("io.ktor:ktor-client-core:3.6.3")
    implementation("io.ktor:ktor-client-cio:3.6.3")
    implementation("io.ktor:ktor-client-content-negotiation:3.6.3")
    implementation("io.ktor:ktor-serialization-kotlinx-json:3.6.3")
    implementation("io.ktor:ktor-client-websockets:3.6.3")

    testImplementation(kotlin("test"))
}

kotlin {
    jvmToolchain(17)
}

// Lock resolved dependency versions for standalone SDK builds so CI can verify
// lockfile freshness and scan gradle.lockfile with osv-scanner. Android embeds
// this directory as a subproject and manages its own dependency resolution.
if (project == rootProject) {
    dependencyLocking {
        lockAllConfigurations()
    }
    tasks.register("resolveDependencyLocks") {
        group = "verification"
        description = "Resolves all lockable configurations to verify or update gradle.lockfile"
        notCompatibleWithConfigurationCache("Filters configurations at execution time")
        doLast {
            configurations.filter { it.isCanBeResolved }.forEach { it.resolve() }
        }
    }
}

tasks.test {
    useJUnitPlatform()
}

publishing {
    publications {
        create<MavenPublication>("maven") {
            from(components["java"])
        }
    }
}
