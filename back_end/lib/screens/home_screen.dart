// lib/screens/home_screen.dart
import 'package:flutter/material.dart';
import '../services/api_service.dart';
import 'checkin_screen.dart';
import 'report_screen.dart';

class HomeScreen extends StatefulWidget {
  const HomeScreen({super.key});
  @override
  State<HomeScreen> createState() => _HomeScreenState();
}

class _HomeScreenState extends State<HomeScreen> {
  Map<String, dynamic> _status = {};
  int  _todayCount = 0;
  int  _monthCount = 0;
  bool _loading    = true;

  static const _green  = Color(0xFF00E676);
  static const _muted  = Color(0xFF78909C);
  static const _card   = Color(0xFF112240);
  static const _yellow = Color(0xFFFFCA28);

  @override
  void initState() {
    super.initState();
    _loadData();
  }

  Future<void> _loadData() async {
    setState(() => _loading = true);
    try {
      final results = await Future.wait([
        ApiService.checkStatus(),
        ApiService.getToday(),
        ApiService.getMonth(),
      ]);
      setState(() {
        _status     = results[0];
        _todayCount = results[1]['total'] ?? 0;
        _monthCount = results[2]['total_records'] ?? 0;
        _loading    = false;
      });
    } catch (_) {
      setState(() => _loading = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final isOnline    = _status['success'] == true;
    final employees   = (_status['employees'] as List?)?.cast<String>() ?? [];

    return Scaffold(
      appBar: AppBar(
        title: const Text('⚡ CHẤM CÔNG'),
        actions: [
          IconButton(
            icon: const Icon(Icons.settings_outlined),
            onPressed: () => Navigator.push(context,
              MaterialPageRoute(builder: (_) => const SettingsScreen()))
              .then((_) => _loadData()),
          ),
          IconButton(
            icon: const Icon(Icons.refresh_rounded),
            onPressed: _loadData,
          ),
        ],
      ),
      body: RefreshIndicator(
        color: _green,
        backgroundColor: _card,
        onRefresh: _loadData,
        child: SingleChildScrollView(
          physics: const AlwaysScrollableScrollPhysics(),
          padding: const EdgeInsets.all(16),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [

              // ── Status bar ────────────────────────────────────────────────
              _StatusBar(isOnline: isOnline, employees: employees),
              const SizedBox(height: 16),

              // ── Stats ─────────────────────────────────────────────────────
              Row(children: [
                _StatCard(
                  value : _loading ? '-' : '$_todayCount',
                  label : 'Hôm nay',
                  color : _green,
                ),
                const SizedBox(width: 10),
                _StatCard(
                  value : _loading ? '-' : '${employees.length}',
                  label : 'Nhân viên',
                  color : Colors.white,
                ),
                const SizedBox(width: 10),
                _StatCard(
                  value : _loading ? '-' : '$_monthCount',
                  label : 'Tháng này',
                  color : _yellow,
                ),
              ]),
              const SizedBox(height: 20),

              // ── Nút chấm công chính ───────────────────────────────────────
              SizedBox(
                width: double.infinity,
                child: ElevatedButton.icon(
                  onPressed: isOnline
                    ? () => Navigator.push(context,
                        MaterialPageRoute(builder: (_) => const CheckinScreen()))
                        .then((_) => _loadData())
                    : null,
                  icon: const Text('📸', style: TextStyle(fontSize: 22)),
                  label: const Text('CHẤM CÔNG NGAY'),
                ),
              ),
              const SizedBox(height: 12),

              // ── Menu grid ─────────────────────────────────────────────────
              Row(children: [
                Expanded(child: _MenuCard(
                  icon : '📊',
                  title: 'Báo cáo',
                  sub  : 'Xem lịch sử',
                  onTap: () => Navigator.push(context,
                    MaterialPageRoute(builder: (_) => const ReportScreen()))
                    .then((_) => _loadData()),
                )),
                const SizedBox(width: 12),
                Expanded(child: _MenuCard(
                  icon : '👤',
                  title: 'Đăng ký',
                  sub  : 'Thêm khuôn mặt',
                  onTap: () => Navigator.push(context,
                    MaterialPageRoute(builder: (_) => const RegisterScreen()))
                    .then((_) => _loadData()),
                )),
              ]),
              const SizedBox(height: 20),

              // ── Danh sách hôm nay ─────────────────────────────────────────
              const Text('CHẤM CÔNG HÔM NAY',
                style: TextStyle(
                  fontSize: 12, color: _muted,
                  fontWeight: FontWeight.w700, letterSpacing: 1,
                )),
              const SizedBox(height: 10),
              _TodayList(count: _todayCount),
            ],
          ),
        ),
      ),
    );
  }
}


// ── Widgets ──────────────────────────────────────────────────────────────────

class _StatusBar extends StatelessWidget {
  final bool isOnline;
  final List<String> employees;
  const _StatusBar({required this.isOnline, required this.employees});

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
      decoration: BoxDecoration(
        color: const Color(0xFF112240),
        borderRadius: BorderRadius.circular(10),
        border: Border.all(color: const Color(0xFF1E3A5F)),
      ),
      child: Row(children: [
        Container(
          width: 10, height: 10,
          decoration: BoxDecoration(
            color: isOnline ? const Color(0xFF00E676) : const Color(0xFFEF5350),
            shape: BoxShape.circle,
            boxShadow: isOnline ? [BoxShadow(
              color: const Color(0xFF00E676).withOpacity(0.5),
              blurRadius: 6,
            )] : null,
          ),
        ),
        const SizedBox(width: 10),
        Expanded(
          child: Text(
            isOnline
              ? 'Server đang chạy — Model: ${employees.join(", ")}'
              : 'Không kết nối được server',
            style: TextStyle(
              fontSize: 13,
              color: isOnline
                ? const Color(0xFF80CBC4)
                : const Color(0xFFEF9A9A),
            ),
            overflow: TextOverflow.ellipsis,
          ),
        ),
      ]),
    );
  }
}


class _StatCard extends StatelessWidget {
  final String value, label;
  final Color  color;
  const _StatCard({required this.value, required this.label, required this.color});

  @override
  Widget build(BuildContext context) {
    return Expanded(
      child: Container(
        padding: const EdgeInsets.symmetric(vertical: 14),
        decoration: BoxDecoration(
          color: const Color(0xFF112240),
          borderRadius: BorderRadius.circular(12),
          border: Border.all(color: const Color(0xFF1E3A5F)),
        ),
        child: Column(children: [
          Text(value, style: TextStyle(
            fontSize: 28, fontWeight: FontWeight.w700, color: color)),
          const SizedBox(height: 4),
          Text(label, style: const TextStyle(
            fontSize: 11, color: Color(0xFF78909C))),
        ]),
      ),
    );
  }
}


class _MenuCard extends StatelessWidget {
  final String icon, title, sub;
  final VoidCallback onTap;
  const _MenuCard({required this.icon, required this.title,
                   required this.sub,  required this.onTap});

  @override
  Widget build(BuildContext context) {
    return GestureDetector(
      onTap: onTap,
      child: Container(
        padding: const EdgeInsets.all(18),
        decoration: BoxDecoration(
          color: const Color(0xFF112240),
          borderRadius: BorderRadius.circular(14),
          border: Border.all(color: const Color(0xFF1E3A5F)),
        ),
        child: Column(children: [
          Text(icon, style: const TextStyle(fontSize: 28)),
          const SizedBox(height: 8),
          Text(title, style: const TextStyle(
            fontSize: 14, fontWeight: FontWeight.w700)),
          Text(sub, style: const TextStyle(
            fontSize: 11, color: Color(0xFF78909C))),
        ]),
      ),
    );
  }
}


class _TodayList extends StatefulWidget {
  final int count;
  const _TodayList({required this.count});
  @override
  State<_TodayList> createState() => _TodayListState();
}

class _TodayListState extends State<_TodayList> {
  List<dynamic> _records = [];

  @override
  void initState() {
    super.initState();
    _load();
  }

  @override
  void didUpdateWidget(_TodayList old) {
    super.didUpdateWidget(old);
    if (old.count != widget.count) _load();
  }

  Future<void> _load() async {
    final data = await ApiService.getToday();
    if (mounted) {
      setState(() {
        _records = (data['records'] as List? ?? []).reversed.toList();
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    if (_records.isEmpty) {
      return Container(
        height: 80,
        alignment: Alignment.center,
        child: const Text('Chưa có ai chấm công hôm nay',
          style: TextStyle(color: Color(0xFF78909C))),
      );
    }
    return Column(
      children: _records.take(8).map((r) => _RecordItem(record: r)).toList(),
    );
  }
}


class _RecordItem extends StatelessWidget {
  final Map record;
  const _RecordItem({required this.record});

  @override
  Widget build(BuildContext context) {
    final conf    = (record['confidence'] ?? 0.0) as num;
    final confPct = (100 - conf.clamp(0, 100)).toInt();
    final addr    = record['address']?.toString() ?? record['city']?.toString() ?? '';

    return Container(
      margin: const EdgeInsets.only(bottom: 8),
      padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 12),
      decoration: BoxDecoration(
        color: const Color(0xFF112240),
        borderRadius: BorderRadius.circular(10),
        border: Border.all(color: const Color(0xFF1E3A5F).withOpacity(0.5)),
      ),
      child: Row(children: [
        Expanded(child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(record['name']?.toString() ?? '',
              style: const TextStyle(fontWeight: FontWeight.w700, fontSize: 14)),
            const SizedBox(height: 3),
            Text('⏰ ${record['time_in'] ?? ''}',
              style: const TextStyle(fontSize: 12, color: Color(0xFF64B5F6))),
            if (addr.isNotEmpty) ...[
              const SizedBox(height: 2),
              Text('📍 $addr',
                style: const TextStyle(fontSize: 11, color: Color(0xFF78909C)),
                overflow: TextOverflow.ellipsis),
            ],
          ],
        )),
        Container(
          padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
          decoration: BoxDecoration(
            color: const Color(0xFF00E676).withOpacity(0.15),
            borderRadius: BorderRadius.circular(20),
          ),
          child: Text('$confPct%',
            style: const TextStyle(
              color: Color(0xFF00E676), fontSize: 12, fontWeight: FontWeight.w700)),
        ),
      ]),
    );
  }
}
