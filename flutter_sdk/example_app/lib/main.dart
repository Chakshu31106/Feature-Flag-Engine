import 'package:flutter/material.dart';
import 'package:flutter_sdk/flutter_sdk.dart';

void main() async {
  WidgetsFlutterBinding.ensureInitialized();

  try {
    await FeatureFlags.initialize();
  } catch (e) {
    debugPrint("SDK init failed: $e");
  }

  runApp(const MyApp());
}

class MyApp extends StatelessWidget {
  const MyApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'Feature Flag Demo',
      debugShowCheckedModeBanner: false,
      home: const HomePage(),
    );
  }
}

class HomePage extends StatefulWidget {
  const HomePage({super.key});

  @override
  State<HomePage> createState() => _HomePageState();
}

class _HomePageState extends State<HomePage> {
  bool checkoutEnabled = false;
  String welcomeMessage = "Loading...";

  @override
  void initState() {
    super.initState();
    loadFlags();
  }

  Future<void> loadFlags() async {
    final enabled =
        await FeatureFlags.isEnabled("new_checkout_flow");

    final message =
        await FeatureFlags.getConfig("welcome_message") ??
        "Config not found";

    setState(() {
      checkoutEnabled = enabled;
      welcomeMessage = message;
    });
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text("Feature Flag Demo"),
      ),
      body: Padding(
        padding: const EdgeInsets.all(20),
        child: Column(
          crossAxisAlignment:
              CrossAxisAlignment.start,
          children: [
            const Text(
              "Feature Flag",
              style: TextStyle(
                fontSize: 24,
                fontWeight: FontWeight.bold,
              ),
            ),

            const SizedBox(height: 10),

            Text(
              checkoutEnabled
                  ? "✅ new_checkout_flow ENABLED"
                  : "❌ new_checkout_flow DISABLED",
              style: const TextStyle(fontSize: 18),
            ),

            const SizedBox(height: 40),

            const Text(
              "Remote Config",
              style: TextStyle(
                fontSize: 24,
                fontWeight: FontWeight.bold,
              ),
            ),

            const SizedBox(height: 10),

            Text(
              welcomeMessage,
              style: const TextStyle(fontSize: 18),
            ),
          ],
        ),
      ),
    );
  }
}