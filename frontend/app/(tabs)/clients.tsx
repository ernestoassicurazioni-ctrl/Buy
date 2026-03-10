import React, { useState, useCallback } from 'react';
import {
  View, Text, StyleSheet, FlatList, TouchableOpacity,
  ActivityIndicator, RefreshControl, Alert,
} from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { useRouter, useFocusEffect } from 'expo-router';
import { Plus, Users, Phone, MapPin, Trash2, Edit2 } from 'lucide-react-native';
import { Colors } from '../../src/colors';
import { clientsApi } from '../../src/api';

export default function ClientsScreen() {
  const router = useRouter();
  const [clients, setClients] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);

  const loadClients = async () => {
    try {
      const data = await clientsApi.getAll();
      setClients(data);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  };

  useFocusEffect(
    useCallback(() => {
      loadClients();
    }, [])
  );

  const handleDelete = (id: string, name: string) => {
    Alert.alert('Elimina Cliente', `Sei sicuro di voler eliminare "${name}"?`, [
      { text: 'Annulla', style: 'cancel' },
      {
        text: 'Elimina', style: 'destructive',
        onPress: async () => {
          try {
            await clientsApi.delete(id);
            loadClients();
          } catch (err) {
            Alert.alert('Errore', 'Impossibile eliminare il cliente');
          }
        },
      },
    ]);
  };

  const renderClient = ({ item }: { item: any }) => (
    <View testID={`client-card-${item.id}`} style={styles.card}>
      <View style={styles.cardHeader}>
        <View style={styles.avatar}>
          <Text style={styles.avatarText}>{item.name.charAt(0).toUpperCase()}</Text>
        </View>
        <View style={styles.cardInfo}>
          <Text style={styles.cardName}>{item.name}</Text>
          {item.vat ? <Text style={styles.cardVat}>P.IVA: {item.vat}</Text> : null}
        </View>
        <View style={styles.cardActions}>
          <TouchableOpacity
            testID={`edit-client-${item.id}`}
            style={styles.actionIconBtn}
            onPress={() => router.push(`/add-client?id=${item.id}&name=${encodeURIComponent(item.name)}&vat=${encodeURIComponent(item.vat || '')}&address=${encodeURIComponent(item.address || '')}&contact=${encodeURIComponent(item.contact || '')}&phone=${encodeURIComponent(item.phone || '')}&email=${encodeURIComponent(item.email || '')}`)}
          >
            <Edit2 size={16} color={Colors.info} />
          </TouchableOpacity>
          <TouchableOpacity
            testID={`delete-client-${item.id}`}
            style={styles.actionIconBtn}
            onPress={() => handleDelete(item.id, item.name)}
          >
            <Trash2 size={16} color={Colors.danger} />
          </TouchableOpacity>
        </View>
      </View>
      {(item.address || item.phone) && (
        <View style={styles.cardFooter}>
          {item.address ? (
            <View style={styles.detailRow}>
              <MapPin size={14} color={Colors.textMuted} />
              <Text style={styles.detailText}>{item.address}</Text>
            </View>
          ) : null}
          {item.phone ? (
            <View style={styles.detailRow}>
              <Phone size={14} color={Colors.textMuted} />
              <Text style={styles.detailText}>{item.phone}</Text>
            </View>
          ) : null}
        </View>
      )}
    </View>
  );

  return (
    <SafeAreaView style={styles.container}>
      <View style={styles.header}>
        <Text style={styles.title}>Clienti</Text>
        <TouchableOpacity
          testID="add-client-btn"
          style={styles.addBtn}
          onPress={() => router.push('/add-client')}
        >
          <Plus size={22} color={Colors.textInverse} />
        </TouchableOpacity>
      </View>

      {loading ? (
        <View style={styles.center}>
          <ActivityIndicator size="large" color={Colors.actionPrimary} />
        </View>
      ) : (
        <FlatList
          data={clients}
          keyExtractor={(item) => item.id}
          renderItem={renderClient}
          contentContainerStyle={styles.listContent}
          refreshControl={<RefreshControl refreshing={refreshing} onRefresh={() => { setRefreshing(true); loadClients(); }} tintColor={Colors.actionPrimary} />}
          ListEmptyComponent={
            <View style={styles.emptyContainer}>
              <Users size={48} color={Colors.textMuted} />
              <Text style={styles.emptyText}>Nessun cliente registrato</Text>
              <Text style={styles.emptySubtext}>Tocca il + per aggiungere un cliente</Text>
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
  addBtn: {
    width: 48, height: 48, borderRadius: 14, backgroundColor: Colors.actionPrimary,
    justifyContent: 'center', alignItems: 'center',
    shadowColor: Colors.actionPrimary, shadowOffset: { width: 0, height: 4 }, shadowOpacity: 0.3, shadowRadius: 8, elevation: 4,
  },
  listContent: { padding: 16, paddingBottom: 100 },
  card: {
    backgroundColor: Colors.bgSecondary, borderRadius: 12, padding: 16, marginBottom: 10,
    borderWidth: 1, borderColor: Colors.borderDefault,
  },
  cardHeader: { flexDirection: 'row', alignItems: 'center' },
  avatar: {
    width: 48, height: 48, borderRadius: 14, backgroundColor: Colors.actionPrimary,
    justifyContent: 'center', alignItems: 'center',
  },
  avatarText: { fontSize: 20, fontWeight: '700', color: Colors.textInverse },
  cardInfo: { flex: 1, marginLeft: 12 },
  cardName: { fontSize: 17, fontWeight: '600', color: Colors.textPrimary },
  cardVat: { fontSize: 13, color: Colors.textMuted, marginTop: 2 },
  cardActions: { flexDirection: 'row', gap: 4 },
  actionIconBtn: { padding: 10, borderRadius: 8, backgroundColor: Colors.bgTertiary },
  cardFooter: { marginTop: 12, paddingTop: 12, borderTopWidth: 1, borderTopColor: Colors.borderDefault, gap: 6 },
  detailRow: { flexDirection: 'row', alignItems: 'center', gap: 6 },
  detailText: { fontSize: 13, color: Colors.textSecondary },
  emptyContainer: { alignItems: 'center', paddingTop: 80, gap: 8 },
  emptyText: { fontSize: 18, fontWeight: '600', color: Colors.textSecondary },
  emptySubtext: { fontSize: 14, color: Colors.textMuted },
});
