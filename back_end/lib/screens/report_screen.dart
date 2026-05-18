import 'package:flutter/material.dart';
import '../services/api_service.dart';
import 'dart:io';
import 'package:camera/camera.dart';
import 'admin_screen.dart';

class ReportScreen extends StatefulWidget {
  const ReportScreen({super.key});
  @override
  State<ReportScreen> createState() => _ReportScreenState();
}

class _ReportScreenState extends State<ReportScreen>
    with SingleTickerProviderStateMixin {

  late TabController _tab;
  List<dynamic> _todayRecords = [];
  List<dynamic> _monthSummary = [];
  bool _loading = true;

  @override
  void initState() {
    super.initState();
    _tab = TabController(length: 2, vsync: this);
    _load();
  }

  @override
  void dispose() { _tab.dispose(); super.dispose(); }

  Future<void> _load() async {
    setState(() => _loading = true);
    final results = await Future.wait([
      ApiService.getToday(),
      ApiService.getMonth(),
    ]);
    setState(() {
      _todayRecords = (results[0]['records'] as List? ?? []).reversed.toList();
      _monthSummary = results[1]['summary'] as List? ?? [];
      _loading      = false;
    });
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('📊 BÁO CÁO'),
        leading: IconButton(
          icon: const Icon(Icons.arrow_back_ios_new),
          onPressed: () => Navigator.pop(context),
        ),
        actions: [IconButton(icon: const Icon(Icons.refresh), onPressed: _load)],
        bottom: TabBar(
          controller: _tab,
          indicatorColor: const Color(0xFF00E676),
          labelColor: const Color(0xFF00E676),
          unselectedLabelColor: const Color(0xFF78909C),
          tabs: const [Tab(text: 'Hôm nay'), Tab(text: 'Tháng này')],
        ),
      ),
      body: _loading
        ? const Center(child: CircularProgressIndicator(color: Color(0xFF00E676)))
        : TabBarView(
            controller: _tab,
            children: [
              _buildTodayTab(),
              _buildMonthTab(),
            ],
          ),
    );
  }

  Widget _buildTodayTab() {
    if (_todayRecords.isEmpty) {
      return const Center(
        child: Text('Chưa có ai chấm công hôm nay',
          style: TextStyle(color: Color(0xFF78909C))));
    }
    return RefreshIndicator(
      onRefresh: _load,
      color: const Color(0xFF00E676),
      child: ListView.builder(
        padding: const EdgeInsets.all(14),
        itemCount: _todayRecords.length,
        itemBuilder: (_, i) => _RecordCard(
          record: _todayRecords[i],
          onDeleted: _load,
        ),
      ),
    );
  }

  Widget _buildMonthTab() {
    if (_monthSummary.isEmpty) {
      return const Center(
        child: Text('Chưa có dữ liệu tháng này',
          style: TextStyle(color: Color(0xFF78909C))));
    }
    return ListView.builder(
      padding: const EdgeInsets.all(14),
      itemCount: _monthSummary.length,
      itemBuilder: (_, i) {
        final s = _monthSummary[i];
        return Card(
          margin: const EdgeInsets.only(bottom: 10),
          child: ListTile(
            title: Text(s['name'] ?? '',
              style: const TextStyle(fontWeight: FontWeight.w700)),
            subtitle: Text('${s['total_days'] ?? 0} ngày công  •  '
                           '${s['total_checkin'] ?? 0} lượt'),
            trailing: Container(
              padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
              decoration: BoxDecoration(
                color: const Color(0xFF00E676).withOpacity(0.15),
                borderRadius: BorderRadius.circular(20),
              ),
              child: Text('${s['total_days'] ?? 0} ngày',
                style: const TextStyle(
                  color: Color(0xFF00E676), fontWeight: FontWeight.w700)),
            ),
          ),
        );
      },
    );
  }
}

class _RecordCard extends StatelessWidget {
  final Map record;
  final VoidCallback onDeleted;

  const _RecordCard({
    required this.record,
    required this.onDeleted,
  });

  @override
  Widget build(BuildContext context) {
    final conf    = (record['confidence'] ?? 0.0) as num;
    final confPct = (100 - conf.clamp(0, 100)).toInt();
    final addr    = record['address']?.toString() ?? record['city']?.toString() ?? '';

    return Card(
      margin: const EdgeInsets.only(bottom: 8),
      child: Padding(
        padding: const EdgeInsets.all(12),
        child: Row(children: [
          Expanded(child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(record['name']?.toString() ?? '',
                style: const TextStyle(fontWeight: FontWeight.w700, fontSize: 15)),
              const SizedBox(height: 4),
              Row(children: [
                const Icon(Icons.access_time, size: 13, color: Color(0xFF64B5F6)),
                const SizedBox(width: 4),
                Text(record['time_in']?.toString() ?? '',
                  style: const TextStyle(fontSize: 12, color: Color(0xFF64B5F6))),
                const SizedBox(width: 10),
                const Icon(Icons.calendar_today, size: 12, color: Color(0xFF78909C)),
                const SizedBox(width: 4),
                Text(record['date']?.toString() ?? '',
                  style: const TextStyle(fontSize: 11, color: Color(0xFF78909C))),
              ]),
              if (addr.isNotEmpty) ...[
                const SizedBox(height: 3),
                Row(children: [
                  const Icon(Icons.location_on, size: 12, color: Color(0xFF78909C)),
                  const SizedBox(width: 4),
                  Expanded(child: Text(addr,
                    style: const TextStyle(fontSize: 11, color: Color(0xFF78909C)),
                    overflow: TextOverflow.ellipsis)),
                ]),
              ],
            ],
          )),
          Row(
            mainAxisSize: MainAxisSize.min,
            children: [
              Container(
                padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 5),
                decoration: BoxDecoration(
                  color: const Color(0xFF00E676).withOpacity(0.15),
                  borderRadius: BorderRadius.circular(20),
                ),
                child: Text(
                  '$confPct%',
                  style: const TextStyle(
                    color: Color(0xFF00E676),
                    fontWeight: FontWeight.w700,
                  ),
                ),
              ),

              const SizedBox(width: 6),

              IconButton(
                icon: const Icon(Icons.delete_outline, color: Colors.red),
                onPressed: () async {
                  final result =
                      await ApiService.deleteAttendance(record['id']);

                  ScaffoldMessenger.of(context).showSnackBar(
                    SnackBar(content: Text(result['message'])),
                  );

                  if (result['success'] == true) {
                    onDeleted();
                  }
                },
              ),
            ],
          ),
        ]),
      ),
    );
  }
}

class RegisterScreen extends StatefulWidget {
  const RegisterScreen({super.key});
  @override
  State<RegisterScreen> createState() => _RegisterScreenState();
}

class _RegisterScreenState extends State<RegisterScreen> {
  final _nameCtrl = TextEditingController();

  final _steps = [
    {'icon': '😐', 'title': 'Nhìn thẳng',   'count': 30, 'arrow': ''},
    {'icon': '⬅️', 'title': 'Quay trái',    'count': 20, 'arrow': '⬅'},
    {'icon': '➡️', 'title': 'Quay phải',    'count': 20, 'arrow': '➡'},
    {'icon': '⬆️', 'title': 'Ngẩng lên',    'count': 20, 'arrow': '⬆'},
    {'icon': '⬇️', 'title': 'Cúi xuống',    'count': 20, 'arrow': '⬇'},
    {'icon': '🔆', 'title': 'Lại gần hơn',  'count': 20, 'arrow': '🔍'},
  ];

  bool   _running    = false;
  bool   _uploading  = false;
  int    _stepIdx    = 0;
  int    _shotCount  = 0;
  String _statusMsg  = '';
  double _progress   = 0;
  bool   _done       = false;

  CameraController? _ctrl;
  bool   _camReady   = false;
  final List<File> _images = [];

  @override
  void initState() { super.initState(); _initCam(); }
  @override
  void dispose()   { _ctrl?.dispose(); super.dispose(); }

  Future<void> _initCam() async {
    final cams  = await availableCameras();
    final front = cams.firstWhere(
      (c) => c.lensDirection == CameraLensDirection.front,
      orElse: () => cams.first);
    _ctrl = CameraController(front, ResolutionPreset.medium, enableAudio: false);
    await _ctrl!.initialize();
    if (mounted) setState(() => _camReady = true);
  }

  int get _totalShots => _steps.fold(0, (s, st) => s + (st['count'] as int));

  Future<void> _startRegistration() async {
    final name = _nameCtrl.text.trim();
    if (name.isEmpty) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Vui lòng nhập tên!')));
      return;
    }

    setState(() { _running = true; _images.clear(); _stepIdx = 0; _done = false; });

    for (int si = 0; si < _steps.length; si++) {
      final step  = _steps[si];
      final count = step['count'] as int;

      setState(() { _stepIdx = si; _shotCount = 0; });

      for (int cd = 2; cd > 0; cd--) {
        if (!_running) return;
        setState(() => _statusMsg = '${step['title']} — bắt đầu sau ${cd}s...');
        await Future.delayed(const Duration(seconds: 1));
      }

      for (int i = 0; i < count; i++) {
        if (!_running) return;
        try {
          final xf = await _ctrl!.takePicture();
          _images.add(File(xf.path));
          setState(() {
            _shotCount = i + 1;
            _progress  = _images.length / _totalShots;
            _statusMsg = '${step['icon']} ${step['title']} (${i+1}/$count)';
          });
          await Future.delayed(const Duration(milliseconds: 350));
        } catch (_) {}
      }
    }

    setState(() { _uploading = true; _statusMsg = 'Đang gửi ảnh lên server...'; });

    final result = await ApiService.registerFace(
      name  : name,
      images: _images,
      onProgress: (cur, total) {
        if (mounted) setState(() => _statusMsg = 'Đang upload ($cur/$total)...');
      },
    );

    if (mounted) {
      setState(() {
        _uploading = false;
        _running   = false;
        _done      = result['success'] == true;
        _statusMsg = result['message'] ?? '';
      });

      if (_done) {
        showDialog(
          context: context,
          builder: (_) => AlertDialog(
            backgroundColor: const Color(0xFF112240),
            title: const Text('✅ Đăng ký thành công!',
              style: TextStyle(color: Color(0xFF00E676))),
            content: Text('${name} đã được đăng ký với ${result['saved']} ảnh.\n'
                          'Model đã được train lại.',
              style: const TextStyle(color: Color(0xFFE0E0E0))),
            actions: [
              TextButton(
                onPressed: () { Navigator.pop(context); Navigator.pop(context); },
                child: const Text('OK', style: TextStyle(color: Color(0xFF00E676))),
              ),
            ],
          ),
        );
      }
    }
  }

  void _cancel() {
    setState(() { _running = false; _uploading = false; _statusMsg = ''; });
  }

  @override
  Widget build(BuildContext context) {
    final step = _stepIdx < _steps.length ? _steps[_stepIdx] : _steps.last;

    return Scaffold(
      appBar: AppBar(
        title: const Text('👤 ĐĂNG KÝ KHUÔN MẶT'),
        leading: IconButton(
          icon: const Icon(Icons.arrow_back_ios_new),
          onPressed: () => Navigator.pop(context),
        ),
      ),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(16),
        child: Column(children: [

          ClipRRect(
            borderRadius: BorderRadius.circular(14),
            child: SizedBox(
              height: 400,
              child: Stack(children: [
                if (_camReady && _ctrl != null)
                  SizedBox.expand(child: CameraPreview(_ctrl!))
                else
                  Container(color: Colors.black,
                    alignment: Alignment.center,
                    child: const CircularProgressIndicator(
                      color: Color(0xFF00E676))),

                Center(
                  child: Container(
                    width: 160, height: 200,
                    decoration: BoxDecoration(
                      border: Border.all(
                        color: _running
                          ? const Color(0xFFFFCA28)
                          : const Color(0xFF00E676).withOpacity(0.6),
                        width: 2),
                      borderRadius: BorderRadius.circular(100),
                    ),
                  ),
                ),

                if (_running && (step['arrow'] as String).isNotEmpty)
                  Center(child: Text(step['arrow'] as String,
                    style: const TextStyle(fontSize: 48,
                      shadows: [Shadow(blurRadius: 10, color: Colors.black)]))),
              ]),
            ),
          ),
          const SizedBox(height: 14),

          TextField(
            controller: _nameCtrl,
            enabled: !_running,
            decoration: const InputDecoration(
              labelText: 'Họ tên nhân viên',
              hintText: 'Ví dụ: Nguyen Van A',
              prefixIcon: Icon(Icons.person_outline, color: Color(0xFF78909C)),
            ),
            style: const TextStyle(color: Colors.white),
          ),
          const SizedBox(height: 14),

          if (_running) ...[
            Row(
              children: List.generate(_steps.length, (i) => Expanded(
                child: Container(
                  height: 5, margin: const EdgeInsets.symmetric(horizontal: 2),
                  decoration: BoxDecoration(
                    color: i < _stepIdx
                      ? const Color(0xFF00C853)
                      : i == _stepIdx
                        ? const Color(0xFFFFCA28)
                        : const Color(0xFF1E3A5F),
                    borderRadius: BorderRadius.circular(3),
                  ),
                ),
              )),
            ),
            const SizedBox(height: 10),

            Container(
              width: double.infinity,
              padding: const EdgeInsets.all(14),
              decoration: BoxDecoration(
                color: const Color(0xFF112240),
                borderRadius: BorderRadius.circular(12),
                border: Border.all(color: const Color(0xFF1E3A5F)),
              ),
              child: Column(children: [
                Text(step['icon'] as String,
                  style: const TextStyle(fontSize: 32)),
                const SizedBox(height: 6),
                Text('${_stepIdx+1}/${_steps.length} — ${step['title']}',
                  style: const TextStyle(
                    fontWeight: FontWeight.w700, color: Color(0xFF00E676))),
                const SizedBox(height: 4),
                Text(_statusMsg,
                  style: const TextStyle(
                    fontSize: 12, color: Color(0xFF78909C))),
                const SizedBox(height: 8),
                ClipRRect(
                  borderRadius: BorderRadius.circular(4),
                  child: LinearProgressIndicator(
                    value: _progress,
                    backgroundColor: const Color(0xFF1E3A5F),
                    valueColor: const AlwaysStoppedAnimation(Color(0xFF00C853)),
                    minHeight: 6,
                  ),
                ),
                const SizedBox(height: 4),
                Text('${_images.length}/$_totalShots ảnh',
                  style: const TextStyle(fontSize: 11, color: Color(0xFF78909C))),
              ]),
            ),
            const SizedBox(height: 10),
          ],

          if (_uploading) ...[
            const LinearProgressIndicator(
              valueColor: AlwaysStoppedAnimation(Color(0xFF00E676))),
            const SizedBox(height: 8),
            Text(_statusMsg,
              style: const TextStyle(fontSize: 13, color: Color(0xFF78909C))),
            const SizedBox(height: 10),
          ],

          if (!_running && !_uploading) ...[
            SizedBox(
              width: double.infinity,
              child: ElevatedButton.icon(
                onPressed: _camReady ? _startRegistration : null,
                icon: const Text('📸', style: TextStyle(fontSize: 20)),
                label: const Text('BẮT ĐẦU ĐĂNG KÝ'),
              ),
            ),
          ] else if (_running) ...[
            SizedBox(
              width: double.infinity,
              child: OutlinedButton(
                onPressed: _cancel,
                style: OutlinedButton.styleFrom(
                  foregroundColor: const Color(0xFFEF5350),
                  side: const BorderSide(color: Color(0xFFEF5350)),
                  shape: RoundedRectangleBorder(
                    borderRadius: BorderRadius.circular(12)),
                  padding: const EdgeInsets.symmetric(vertical: 14),
                ),
                child: const Text('Huỷ'),
              ),
            ),
          ],
        ]),
      ),
    );
  }
}

class SettingsScreen extends StatefulWidget {
  const SettingsScreen({super.key});
  @override
  State<SettingsScreen> createState() => _SettingsScreenState();
}

class _SettingsScreenState extends State<SettingsScreen> {
  final _urlCtrl  = TextEditingController();
  String _status  = '';
  bool   _testing = false;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    final url = await ApiService.getServerUrl();
    setState(() => _urlCtrl.text = url);
  }

  Future<void> _save() async {
    await ApiService.saveServerUrl(_urlCtrl.text.trim());
    if (mounted) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Đã lưu URL server!')));
    }
  }

  Future<void> _test() async {
    setState(() { _testing = true; _status = 'Đang kiểm tra...'; });
    await ApiService.saveServerUrl(_urlCtrl.text.trim());
    final data = await ApiService.checkStatus();
    setState(() {
      _testing = false;
      _status  = data['success'] == true
        ? '✅ Kết nối thành công!\nNhân viên: ${(data['employees'] as List?)?.join(", ") ?? "chưa có"}'
        : '❌ ${data['message']}';
    });
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('⚙️ CÀI ĐẶT'),
        leading: IconButton(
          icon: const Icon(Icons.arrow_back_ios_new),
          onPressed: () => Navigator.pop(context),
        ),
      ),
      body: Padding(
        padding: const EdgeInsets.all(20),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            const Text('URL Server Flask',
              style: TextStyle(
                fontSize: 13, color: Color(0xFF78909C),
                fontWeight: FontWeight.w700, letterSpacing: 1)),
            const SizedBox(height: 8),
            TextField(
              controller: _urlCtrl,
              keyboardType: TextInputType.url,
              decoration: const InputDecoration(
                hintText: 'http://192.168.1.5:5000',
                prefixIcon: Icon(Icons.link, color: Color(0xFF78909C)),
              ),
              style: const TextStyle(color: Colors.white, fontSize: 14),
            ),
            const SizedBox(height: 8),
            const Text(
              'Dùng IP máy tính trong cùng WiFi hoặc link ngrok HTTPS',
              style: TextStyle(fontSize: 12, color: Color(0xFF78909C))),
            const SizedBox(height: 16),
            Row(children: [
              Expanded(
                child: ElevatedButton(
                  onPressed: _test,
                  child: _testing
                    ? const SizedBox(width: 18, height: 18,
                        child: CircularProgressIndicator( 
                          strokeWidth: 2, color: Color(0xFF00E676)))
                    : const Text('Kiểm tra kết nối'),
                ),
              ),
              const SizedBox(width: 10),
              Expanded(
                child: OutlinedButton(
                  onPressed: _save,
                  style: OutlinedButton.styleFrom(
                    foregroundColor: const Color(0xFF00E676),
                    side: const BorderSide(color: Color(0xFF00C853)),
                    padding: const EdgeInsets.symmetric(vertical: 16),
                    shape: RoundedRectangleBorder(
                      borderRadius: BorderRadius.circular(12)),
                  ),
                  child: const Text('Lưu'),
                ),
              ),
            ]),

            if (_status.isNotEmpty) ...[
              const SizedBox(height: 14),
              Container(
                width: double.infinity,
                padding: const EdgeInsets.all(12),
                decoration: BoxDecoration(
                  color: const Color(0xFF112240),
                  borderRadius: BorderRadius.circular(10),
                  border: Border.all(color: const Color(0xFF1E3A5F)),
                ),
                child: Text(_status,
                  style: TextStyle(
                    fontSize: 13,
                    color: _status.startsWith('✅')
                      ? const Color(0xFF00E676)
                      : const Color(0xFFEF9A9A))),
              ),
            ],

            const SizedBox(height: 24),
            const Divider(color: Color(0xFF1E3A5F)),
            const SizedBox(height: 16),

            const Text(
              'Quản trị hệ thống',
              style: TextStyle(
                fontSize: 13,
                color: Color(0xFF78909C),
                fontWeight: FontWeight.w700,
                letterSpacing: 1,
              ),
            ),

            const SizedBox(height: 10),

            SizedBox(
              width: double.infinity,
              child: ElevatedButton.icon(
                icon: const Icon(Icons.admin_panel_settings_rounded),
                label: const Text('QUẢN LÝ CHẤM CÔNG'),
                style: ElevatedButton.styleFrom(
                  backgroundColor: const Color(0xFF112240),
                  foregroundColor: const Color(0xFF00E676),
                  side: const BorderSide(color: Color(0xFF00E676)),
                  padding: const EdgeInsets.symmetric(vertical: 16),
                  shape: RoundedRectangleBorder(
                    borderRadius: BorderRadius.circular(12),
                  ),
                ),
                onPressed: () {
                  Navigator.push(
                    context,
                    MaterialPageRoute(
                      builder: (_) => const AdminPasswordScreen(),
                    ),
                  );
                },
              ),
            ),
          ],
        ),
      ),
    );
  }
}
