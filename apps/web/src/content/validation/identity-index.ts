type Identifiable = {
  id: string;
};

export class IdentityIndex<T extends Identifiable> {
  private readonly records = new Map<string, T>();

  constructor(entries: readonly T[], collectionName: string) {
    for (const entry of entries) {
      if (this.records.has(entry.id)) {
        throw new Error(`Duplicate ID in ${collectionName}: ${entry.id}`);
      }

      this.records.set(entry.id, entry);
    }
  }

  public has(id: string): boolean {
    return this.records.has(id);
  }

  public get(id: string): T | undefined {
    return this.records.get(id);
  }
}
