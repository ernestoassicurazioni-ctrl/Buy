import React, { useState, useCallback } from 'react';
import {
  View, Text, StyleSheet, FlatList, TouchableOpacity,
  ActivityIndicator, RefreshControl, Alert, Linking, Platform, TextInput,
} from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { useRouter, useFocusEffect } from 'expo-router';
import { Plus, ArrowDownCircle, ArrowUpCircle, Trash2, Package, Download, FileText, Search, X } from 'lucide-react-native';
import { Colors } from '../../src/colors';
import { movementsApi } from '../../src/api';

export default function MovementsScreen() {
  const router = useRouter();
  const [movements, setMovements] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [filter, setFilter] = useState<string | null>(null);
  const [downloading, setDownloading] = useState(false);
  const [searchQuery, setSearchQuery] = useState('');
  const [searchActive, setSearchActive] = useState(false);

  const loadMovements = async () => {
    try {
      const params: any = {};
      if (filter) params.movement_type = filter;
      if (searchQuery.trim()) params.search = searchQuery.trim();
      const data = await movementsApi.getAll(params);
      setMovements(data);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  };

  useFocusEffect(
    useCallback(() => {
      loadMovements();
    }, [filter, searchQuery])
  );

  const handleDelete = (id: string) => {
    Alert.alert('Elimina Movimento', 'Sei sicuro di voler eliminare questo movimento?', [
      { text: 'Annulla', style: 'cancel' },
      {
        text: 'Elimina', style: 'destructive',
        onPress: async () => {
          try {
            await movementsApi.delete(id);
            loadMovements();
          } catch (err) {
            Alert.alert('Errore', 'Impossibile eliminare il movimento');
          }
        },
      },
    ]);
  };

  const handleExportPdf = async () => {
    setDownloading(true);
    try {
      const url = await movementsApi.getExportPdfUrl();
      if (Platform.OS === 'web') {
        window.open(url, '_blank');
      } else {
        await Linking.openURL(url);
      }
    } catch (err) {
      Alert.alert('Errore', 'Impossibile scaricare il PDF');
    } finally {
      setDownloading(false);
    }
  };

  const formatDate = (isoString: string) => {
    const d = new Date(isoString);
    return d.toLocaleDateString('it-IT', { day: '2-digit', month: 'short', year: 'numeric' });
  };

  const renderMovement = ({ item }: { item: any }) => (
    <View testID={`movement-card-${item.id}`} style={styles.card}>
      <View style={styles.cardRow}>
        <View style={[styles.badge, { backgroundColor: item.movement_type === 'carico' ? 'rgba(34,197,94,0.15)' : 'rgba(239,68,68,0.15)' }]}>
          {item.movement_type === 'carico' ? (
            <ArrowDownCircle size={22} color={Colors.success} />
          ) : (
            <ArrowUpCircle size={22} color={Colors.danger} />
          )}
        </View>
        <View style={styles.cardInfo}>
          <Text style={styles.cardClient}>{item.client_name}</Text>
          <View style={styles.cardMeta}>
            {item.trip_number ? (
              <View style={styles.tripTag}>
                <Text style={styles.tripTagText}>VG {item.trip_number}</Text>
              </View>
            ) : null}
            <View style={styles.palletTag}>
              <Package size={12} color={Colors.actionPrimary} />
              <Text style={styles.palletTagText}>{item.pallet_type}</Text>
            </View>
            <Text style={styles.cardDate}>{formatDate(item.movement_date || item.created_at)}</Text>
          </View>
          {item.notes ? <Text style={styles.cardNotes}>{item.notes}</Text> : null}
          {item.location ? <Text style={styles.cardLocation}>{item.location}</Text> : null}
        </View>
        <View style={styles.cardRight}>
          <Text style={[styles.cardQty, { color: item.movement_type === 'carico' ? Colors.success : Colors.danger }]}>
            {item.movement_type === 'carico' ? '+' : '-'}{item.quantity}
          </Text>
          <TouchableOpacity testID={`delete-movement-${item.id}`} onPress={() => handleDelete(item.id)} style={styles.deleteBtn}>
            <Trash2 size={16} color={Colors.danger} />
          </TouchableOpacity>
        </View>
      </View>
    </View>
  );

  return (
    <SafeAreaView style={styles.container}>
      {/* Header */}
      <View style={styles.header}>
        <Text style={styles.title}>Movimenti</Text>
        <View style={styles.headerActions}>
          <TouchableOpacity
            testID="export-movements-pdf-btn"
            style={[styles.exportBtn, downloading && { opacity: 0.6 }]}
            onPress={handleExportPdf}
            disabled={downloading}
          >
            {downloading ? (
              <ActivityIndicator size="small" color={Colors.textInverse} />
            ) : (
              <>
                <Download size={16} color={Colors.textInverse} />
                <Text style={styles.exportBtnText}>PDF</Text>
              </>
            )}
          </TouchableOpacity>
          <TouchableOpacity
            testID="add-movement-btn"
            style={styles.addBtn}
            onPress={() => router.push('/add-movement')}
          >
            <Plus size={22} color={Colors.textInverse} />
          </TouchableOpacity>
        </View>
      </View>

      {/* Filters */}
      <View style={styles.filterRow}>
        {[null, 'carico', 'scarico'].map((f) => (
          <TouchableOpacity
            key={f || 'all'}
            testID={`filter-${f || 'all'}`}
            style={[styles.filterBtn, filter === f && styles.filterActive]}
            onPress={() => setFilter(f)}
          >
            <Text style={[styles.filterText, filter === f && styles.filterTextActive]}>
              {f === null ? 'Tutti' : f === 'carico' ? 'Carichi' : 'Scarichi'}
            </Text>
          </TouchableOpacity>
        ))}
      </View>

      {/* Search Bar */}
      <View style={styles.searchContainer}>
        <Search size={18} color={Colors.textMuted} />
        <TextInput
          testID="search-trip-input"
          style={styles.searchInput}
          placeholder="Cerca per N. Viaggio o cliente..."
          placeholderTextColor={Colors.textMuted}
          value={searchQuery}
          onChangeText={setSearchQuery}
          returnKeyType="search"
        />
        {searchQuery.length > 0 && (
          <TouchableOpacity testID="clear-search-btn" onPress={() => setSearchQuery('')}>
            <X size={18} color={Colors.textMuted} />
          </TouchableOpacity>
        )}
      </View>

      {loading ? (
        <View style={styles.center}>
          <ActivityIndicator size="large" color={Colors.actionPrimary} />
        </View>
      ) : (
        <FlatList
          data={movements}
          keyExtractor={(item) => item.id}
          renderItem={renderMovement}
          contentContainerStyle={styles.listContent}
          refreshControl={<RefreshControl refreshing={refreshing} onRefresh={() => { setRefreshing(true); loadMovements(); }} tintColor={Colors.actionPrimary} />}
          ListEmptyComponent={
            <View style={styles.emptyContainer}>
              <Package size={48} color={Colors.textMuted} />
              <Text style={styles.emptyText}>Nessun movimento registrato</Text>
              <Text style={styles.emptySubtext}>Tocca il + per aggiungere un movimento</Text>
            </View>
          }
        />
      )}
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: Colors.bgPrimary },
  center: { flex: 1, justifyContent: 'center', alignItems: 'center' },
  header: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', padding: 16, paddingBottom: 8 },
  title: { fontSize: 28, fontWeight: '700', color: Colors.textPrimary },
  headerActions: { flexDirection: 'row', gap: 8, alignItems: 'center' },
  exportBtn: {
    flexDirection: 'row', alignItems: 'center', gap: 4,
    paddingHorizontal: 14, height: 48, borderRadius: 14, backgroundColor: Colors.info,
  },
  exportBtnText: { fontSize: 13, fontWeight: '700', color: Colors.textInverse },
  addBtn: {
    width: 48, height: 48, borderRadius: 14, backgroundColor: Colors.actionPrimary,
    justifyContent: 'center', alignItems: 'center',
    shadowColor: Colors.actionPrimary, shadowOffset: { width: 0, height: 4 }, shadowOpacity: 0.3, shadowRadius: 8, elevation: 4,
  },
  filterRow: { flexDirection: 'row', paddingHorizontal: 16, gap: 8, marginBottom: 8 },
  filterBtn: { paddingHorizontal: 16, paddingVertical: 10, borderRadius: 8, backgroundColor: Colors.bgSecondary, borderWidth: 1, borderColor: Colors.borderDefault },
  filterActive: { backgroundColor: Colors.actionPrimary, borderColor: Colors.actionPrimary },
  filterText: { fontSize: 14, fontWeight: '600', color: Colors.textSecondary },
  filterTextActive: { color: Colors.textInverse },
  searchContainer: {
    flexDirection: 'row', alignItems: 'center', backgroundColor: Colors.bgSecondary,
    borderRadius: 10, paddingHorizontal: 14, marginHorizontal: 16, marginBottom: 8,
    borderWidth: 1, borderColor: Colors.borderDefault, height: 48,
  },
  searchInput: { flex: 1, marginLeft: 10, fontSize: 15, color: Colors.textPrimary },
  listContent: { padding: 16, paddingBottom: 100 },
  card: {
    backgroundColor: Colors.bgSecondary, borderRadius: 12, padding: 14, marginBottom: 10,
    borderWidth: 1, borderColor: Colors.borderDefault,
  },
  cardRow: { flexDirection: 'row', alignItems: 'flex-start' },
  badge: { width: 44, height: 44, borderRadius: 12, justifyContent: 'center', alignItems: 'center' },
  cardInfo: { flex: 1, marginLeft: 12 },
  cardClient: { fontSize: 16, fontWeight: '600', color: Colors.textPrimary },
  cardMeta: { flexDirection: 'row', alignItems: 'center', gap: 8, marginTop: 4 },
  palletTag: { flexDirection: 'row', alignItems: 'center', gap: 4, backgroundColor: 'rgba(245,158,11,0.1)', paddingHorizontal: 8, paddingVertical: 2, borderRadius: 4 },
  palletTagText: { fontSize: 11, fontWeight: '700', color: Colors.actionPrimary },
  tripTag: { backgroundColor: 'rgba(59,130,246,0.1)', paddingHorizontal: 8, paddingVertical: 2, borderRadius: 4 },
  tripTagText: { fontSize: 11, fontWeight: '700', color: Colors.info },
  cardDate: { fontSize: 12, color: Colors.textMuted },
  cardNotes: { fontSize: 13, color: Colors.textSecondary, marginTop: 4, fontStyle: 'italic' },
  cardLocation: { fontSize: 12, color: Colors.textMuted, marginTop: 2 },
  cardRight: { alignItems: 'flex-end', gap: 8 },
  cardQty: { fontSize: 22, fontWeight: '900' },
  deleteBtn: { padding: 8 },
  emptyContainer: { alignItems: 'center', paddingTop: 80, gap: 8 },
  emptyText: { fontSize: 18, fontWeight: '600', color: Colors.textSecondary },
  emptySubtext: { fontSize: 14, color: Colors.textMuted },
});
