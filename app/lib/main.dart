// Probe app for Optics issue #886: each widget exposes one Flutter signal,
// so the accessibility tree of a debug and a release build can be compared.
import 'package:flutter/material.dart';

void main() => runApp(const LabApp());

class LabApp extends StatelessWidget {
  const LabApp({super.key});

  @override
  Widget build(BuildContext context) {
    return const MaterialApp(title: 'Flutter Lab', home: LabPage());
  }
}

class LabPage extends StatefulWidget {
  const LabPage({super.key});

  @override
  State<LabPage> createState() => _LabPageState();
}

class _LabPageState extends State<LabPage> {
  String _status = 'Pressed: none';
  bool _notify = false;

  void _pressed(String name) => setState(() => _status = 'Pressed: $name');

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('Flutter Lab'),
        actions: [
          // W6: icon only, named by its tooltip.
          IconButton(
            icon: const Icon(Icons.settings),
            tooltip: 'Settings',
            onPressed: () => _pressed('Settings'),
          ),
        ],
      ),
      body: Padding(
        padding: const EdgeInsets.all(12),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            // W0: status line, read to confirm a press landed.
            Text(_status, key: const ValueKey('status_text')),
            const SizedBox(height: 8),
            // W1: a ValueKey only; no Semantics identifier.
            ElevatedButton(
              key: const ValueKey('key_only_button'),
              onPressed: () => _pressed('Continue'),
              child: const Text('Continue'),
            ),
            // W2: Semantics(identifier:), which Flutter maps to resource-id / accessibilityIdentifier.
            Semantics(
              identifier: 'sem_id_button',
              child: ElevatedButton(
                onPressed: () => _pressed('Pay now'),
                child: const Text('Pay now'),
              ),
            ),
            // W3: two child texts that the button merges into one label.
            ElevatedButton(
              key: const ValueKey('merged_button'),
              onPressed: () => _pressed('Sign in'),
              child: const Column(
                mainAxisSize: MainAxisSize.min,
                children: [Text('Sign in'), Text('Tap to continue')],
              ),
            ),
            // W4: a text field with a label and a hint.
            const TextField(
              key: ValueKey('email_field'),
              decoration: InputDecoration(labelText: 'Email address', hintText: 'you@example.com'),
            ),
            // W5: tappable area with no button semantics.
            GestureDetector(
              key: const ValueKey('gesture_area'),
              onTap: () => _pressed('Tap area'),
              child: Container(
                padding: const EdgeInsets.all(12),
                color: Colors.amber.shade100,
                child: const Text('Tap area'),
              ),
            ),
            // W7: a switch with a label.
            SwitchListTile(
              key: const ValueKey('notify_switch'),
              title: const Text('Notifications'),
              value: _notify,
              onChanged: (v) => setState(() => _notify = v),
            ),
            // W8: lazy list; items past the screen are not built.
            Expanded(
              child: ListView.builder(
                key: const ValueKey('lazy_list'),
                itemCount: 100,
                itemBuilder: (context, i) => ListTile(
                  key: ValueKey('item_$i'),
                  title: Text('Item $i'),
                  onTap: () => _pressed('Item $i'),
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }
}
