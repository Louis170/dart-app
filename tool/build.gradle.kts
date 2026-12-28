plugins { id("org.jetbrains.kotlin.jvm"); application }
kotlin { compilerOptions { jvmTarget.set(org.jetbrains.kotlin.gradle.dsl.JvmTarget.JVM_17) } }
java { sourceCompatibility = JavaVersion.VERSION_17; targetCompatibility = JavaVersion.VERSION_17 }
dependencies { implementation(project(":vision")); implementation("com.microsoft.onnxruntime:onnxruntime:1.20.0") }
application { mainClass.set("ToolKt") }
