pluginManagement { repositories { google(); mavenCentral(); gradlePluginPortal() } }
dependencyResolutionManagement { repositories { google(); mavenCentral() } }
rootProject.name = "bullseye"
include(":vision", ":app")
if (file("tool").exists()) include(":tool")
