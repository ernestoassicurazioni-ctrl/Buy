import React, { useState, useCallback } from 'react';
import {
  View, Text, StyleSheet, ScrollView, TouchableOpacity,
  ActivityIndicator, RefreshControl,
} from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { useRouter, useFocusEffect } from 'expo-router';
import AsyncStorage from '@react-native-async-storage/async-storage';
import { Package, ArrowDownCircle, ArrowUpCircle, LogOut, TrendingUp, Users, Calendar } from 'lucide-react-native';
import { Colors } from '../../src/colors';
import { dashboardApi } from '../../src/api';

export default function DashboardScreen() {
  const router = useRouter();
  const [stats, setStats] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [userName, setUserName] = useState('');

  const loadData = async () => {
    try {
      const userData = await AsyncStorage.getItem('user_data');
      if (userData) {
        const user = JSON.parse(userData);
        setUserName(user.name);
      }
      const data = await dashboardApi.getStats();
      setStats(data);
    } catch (err: any) {
      if (err.message?.includes('401') || err.message?.includes('Token')) {
        await AsyncStorage.removeItem('auth_token');
        await AsyncStorage.removeItem('user_data');
        router.replace('/');
      }
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  };

  useFocusEffect(
    useCallback(() => {
      loadData();
    }, [])
  );

  const handleLogout = async () => {
    await AsyncStorage.removeItem('auth_token');
    await AsyncStorage.removeItem('user_data');
    router.replace('/');
  };

  const onRefresh = () => {
    setRefreshing(true);
    loadData();
  };

  if (loading) {
    return (
      <SafeAreaView style={styles.container}>
        <View style={styles.center}>
          <ActivityIndicator size="large" color={Colors.actionPrimary} />
        </View>
      </SafeAreaView>
    );
  }

  return (
    <SafeAreaView style={styles.container}>
      <ScrollView
        contentContainerStyle={styles.scrollContent}
        refreshControl={<RefreshControl refreshing={refreshing} onRefresh={onRefresh} tintColor={Colors.actionPrimary} />}
      >
        {/* Header */}
        <View style={styles.header}>
          <View>
            <Text style={styles.greeting}>Ciao, {userName || 'Autista'}</Text>
            <Text style={styles.subtitle}>Panoramica</Text>
          </View>
          <TouchableOpacity testID="logout-btn" onPress={handleLogout} style={styles.logoutBtn}>
            <LogOut size={22} color={Colors.textSecondary} />
          </TouchableOpacity>
        </View>

        {/* Stats Cards */}
        <View style={styles.statsRow}>
          <View style={[styles.statCard, { borderLeftColor: Colors.success }]}>
            <ArrowDownCircle size={24} color={Colors.success} />
            <Text style={styles.statNumber}>{stats?.total_loaded || 0}</Text>
            <Text style={styles.statLabel}>CARICATI</Text>
          </View>
          <View style={[styles.statCard, { borderLeftColor: Colors.danger }]}>
            <ArrowUpCircle size={24} color={Colors.danger} />
            <Text style={styles.statNumber}>{stats?.total_unloaded || 0}</Text>
            <Text style={styles.statLabel}>SCARICATI</Text>
          </View>
        </View>

        <View style={styles.statsRow}>
          <View style={[styles.statCard, { borderLeftColor: Colors.actionPrimary }]}>
            <TrendingUp size={24} color={Colors.actionPrimary} />
            <Text style={styles.statNumber}>{stats?.balance || 0}</Text>
            <Text style={styles.statLabel}>SALDO</Text>
          </View>
          <View style={[styles.statCard, { borderLeftColor: Colors.info }]}>
            <Users size={24} color={Colors.info} />
            <Text style={styles.statNumber}>{stats?.active_clients || 0}</Text>
            <Text style={styles.statLabel}>CLIENTI</Text>
          </View>
        </View>

        {/* Today */}
        <View style={styles.todayCard}>
          <Calendar size={20} color={Colors.actionPrimary} />
          <Text style={styles.todayText}>Movimenti oggi: </Text>
          <Text style={styles.todayNumber}>{stats?.today_movements || 0}</Text>
        </View>

        {/* Quick Actions */}
        <Text style={styles.sectionTitle}>Azioni Rapide</Text>
        <View style={styles.actionsRow}>
          <TouchableOpacity
            testID="quick-load-btn"
            style={[styles.actionBtn, { backgroundColor: 'rgba(34, 197, 94, 0.15)' }]}
            onPress={() => router.push('/add-movement?type=carico')}
          >
            <ArrowDownCircle size={28} color={Colors.success} />
            <Text style={[styles.actionText, { color: Colors.success }]}>Nuovo Carico</Text>
          </TouchableOpacity>
          <TouchableOpacity
            testID="quick-unload-btn"
            style={[styles.actionBtn, { backgroundColor: 'rgba(239, 68, 68, 0.15)' }]}
            onPress={() => router.push('/add-movement?type=scarico')}
          >
            <ArrowUpCircle size={28} color={Colors.danger} />
            <Text style={[styles.actionText, { color: Colors.danger }]}>Nuovo Scarico</Text>
          </TouchableOpacity>
        </View>

        {/* By Type */}
        {stats?.by_type && (
          <>
            <Text style={styles.sectionTitle}>Per Tipo Bancale</Text>
            {Object.entries(stats.by_type).map(([type, data]: [string, any]) => (
              <View key={type} style={styles.typeCard}>
                <View style={styles.typeHeader}>
                  <Package size={18} color={Colors.actionPrimary} />
                  <Text style={styles.typeName}>{type}</Text>
                </View>
                <View style={styles.typeStats}>
                  <View style={styles.typeStat}>
                    <Text style={[styles.typeStatNum, { color: Colors.success }]}>+{data.loaded}</Text>
                    <Text style={styles.typeStatLabel}>Caricati</Text>
                  </View>
                  <View style={styles.typeStat}>
                    <Text style={[styles.typeStatNum, { color: Colors.danger }]}>-{data.unloaded}</Text>
                    <Text style={styles.typeStatLabel}>Scaricati</Text>
                  </View>
                  <View style={styles.typeStat}>
                    <Text style={[styles.typeStatNum, { color: Colors.actionPrimary }]}>{data.balance}</Text>
                    <Text style={styles.typeStatLabel}>Saldo</Text>
                  </View>
                </View>
              </View>
            ))}
          </>
        )}

        {/* Recent Movements */}
        {stats?.recent_movements?.length > 0 && (
          <>
            <Text style={styles.sectionTitle}>Attività Recente</Text>
            {stats.recent_movements.map((m: any) => (
              <View key={m.id} style={styles.movementCard}>
                <View style={[styles.movementBadge, { backgroundColor: m.movement_type === 'carico' ? 'rgba(34,197,94,0.2)' : 'rgba(239,68,68,0.2)' }]}>
                  {m.movement_type === 'carico' ? (
                    <ArrowDownCircle size={18} color={Colors.success} />
                  ) : (
                    <ArrowUpCircle size={18} color={Colors.danger} />
                  )}
                </View>
                <View style={styles.movementInfo}>
                  <Text style={styles.movementClient}>{m.client_name}</Text>
                  <Text style={styles.movementDetail}>{m.pallet_type} · {m.quantity} bancali</Text>
                </View>
                <Text style={[styles.movementQty, { color: m.movement_type === 'carico' ? Colors.success : Colors.danger }]}>
                  {m.movement_type === 'carico' ? '+' : '-'}{m.quantity}
                </Text>
              </View>
            ))}
          </>
        )}

        <View style={{ height: 24 }} />
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: Colors.bgPrimary },
  center: { flex: 1, justifyContent: 'center', alignItems: 'center' },
  scrollContent: { padding: 16, paddingBottom: 100 },
  header: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', marginBottom: 24 },
  greeting: { fontSize: 14, color: Colors.textSecondary, marginBottom: 2 },
  subtitle: { fontSize: 28, fontWeight: '700', color: Colors.textPrimary },
  logoutBtn: { padding: 12, backgroundColor: Colors.bgSecondary, borderRadius: 12, borderWidth: 1, borderColor: Colors.borderDefault },
  statsRow: { flexDirection: 'row', gap: 12, marginBottom: 12 },
  statCard: {
    flex: 1, backgroundColor: Colors.bgSecondary, borderRadius: 12, padding: 16,
    borderWidth: 1, borderColor: Colors.borderDefault, borderLeftWidth: 3,
  },
  statNumber: { fontSize: 28, fontWeight: '900', color: Colors.textPrimary, marginTop: 8 },
  statLabel: { fontSize: 11, fontWeight: '600', color: Colors.textMuted, marginTop: 4, letterSpacing: 1 },
  todayCard: {
    flexDirection: 'row', alignItems: 'center', backgroundColor: Colors.bgSecondary,
    borderRadius: 12, padding: 16, marginBottom: 24, borderWidth: 1, borderColor: Colors.borderDefault,
  },
  todayText: { fontSize: 16, color: Colors.textSecondary, marginLeft: 10 },
  todayNumber: { fontSize: 20, fontWeight: '700', color: Colors.actionPrimary },
  sectionTitle: { fontSize: 18, fontWeight: '700', color: Colors.textPrimary, marginBottom: 12, marginTop: 8 },
  actionsRow: { flexDirection: 'row', gap: 12, marginBottom: 24 },
  actionBtn: {
    flex: 1, borderRadius: 12, padding: 20, alignItems: 'center', gap: 8,
    borderWidth: 1, borderColor: Colors.borderDefault,
  },
  actionText: { fontSize: 14, fontWeight: '700' },
  typeCard: {
    backgroundColor: Colors.bgSecondary, borderRadius: 12, padding: 16,
    marginBottom: 12, borderWidth: 1, borderColor: Colors.borderDefault,
  },
  typeHeader: { flexDirection: 'row', alignItems: 'center', gap: 8, marginBottom: 12 },
  typeName: { fontSize: 16, fontWeight: '700', color: Colors.textPrimary },
  typeStats: { flexDirection: 'row', justifyContent: 'space-around' },
  typeStat: { alignItems: 'center' },
  typeStatNum: { fontSize: 20, fontWeight: '700' },
  typeStatLabel: { fontSize: 11, color: Colors.textMuted, marginTop: 2 },
  movementCard: {
    flexDirection: 'row', alignItems: 'center', backgroundColor: Colors.bgSecondary,
    borderRadius: 12, padding: 14, marginBottom: 8, borderWidth: 1, borderColor: Colors.borderDefault,
  },
  movementBadge: { width: 40, height: 40, borderRadius: 10, justifyContent: 'center', alignItems: 'center' },
  movementInfo: { flex: 1, marginLeft: 12 },
  movementClient: { fontSize: 15, fontWeight: '600', color: Colors.textPrimary },
  movementDetail: { fontSize: 13, color: Colors.textSecondary, marginTop: 2 },
  movementQty: { fontSize: 18, fontWeight: '700' },
});
