import Database from "better-sqlite3"
import {AgentRunner} from "@copilotkit/runtime/v2"
import {ReplaySubject, Observable} from "rxjs"
import {EventType, compactEvents} from "@ag-ui/client"
import {finalizeRunEvents} from "@copilotkit/shared"

interface RunRequest {
    threadId: string
    agent: any
    input: any
}

interface ConnectRequest {
    threadId: string
}

interface ThreadRecord {
    id: string
    name: string | null
    title: string | null
    agentId: string
    archived: boolean
    createdAt: string
    updatedAt: string
}

interface HistoricRun {
    threadId: string
    runId: string
    agentId: string
    events: any[]
    messages: any[]
    createdAt: number
}

export class SQLiteAgentRunner extends AgentRunner {
    private db: Database.Database
    private runningThreads = new Map<string, {stopRequested: boolean; agent: any}>()

    constructor(dbPath: string) {
        super()
        this.db = new Database(dbPath)
        this.db.pragma("journal_mode = WAL")
        this.init()
    }

    private init() {
        this.db.exec(`
            CREATE TABLE IF NOT EXISTS threads (
                thread_id TEXT PRIMARY KEY,
                agent_id TEXT NOT NULL,
                name TEXT,
                title TEXT,
                archived INTEGER DEFAULT 0,
                created_at TEXT DEFAULT (datetime('now')),
                updated_at TEXT DEFAULT (datetime('now'))
            )
        `)
        this.db.exec(`
            CREATE TABLE IF NOT EXISTS thread_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                thread_id TEXT NOT NULL,
                run_id TEXT NOT NULL,
                agent_id TEXT NOT NULL,
                event_data TEXT NOT NULL,
                created_at TEXT DEFAULT (datetime('now')),
                FOREIGN KEY (thread_id) REFERENCES threads(thread_id)
            )
        `)
        this.db.exec(`
            CREATE TABLE IF NOT EXISTS thread_messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                thread_id TEXT NOT NULL,
                run_id TEXT NOT NULL,
                messages_data TEXT NOT NULL,
                created_at TEXT DEFAULT (datetime('now')),
                FOREIGN KEY (thread_id) REFERENCES threads(thread_id)
            )
        `)
    }

    run(request: RunRequest): Observable<any> {
        const {threadId, agent, input} = request
        const runId = input.runId || crypto.randomUUID()

        if (this.runningThreads.has(threadId)) {
            throw new Error("Thread already running")
        }

        this.runningThreads.set(threadId, {stopRequested: false, agent})

        this.ensureThread(threadId, agent.agentId || "default")

        const subject = new ReplaySubject<any>(Infinity)
        const currentEvents: any[] = []
        const seenMessageIds = new Set<string>()

        const runAgent = async () => {
            try {
                await agent.runAgent(input, {
                    onEvent: ({event}: {event: any}) => {
                        subject.next(event)
                        currentEvents.push(event)
                    },
                    onNewMessage: ({message}: {message: any}) => {
                        seenMessageIds.add(message.id)
                    },
                    onRunStartedEvent: () => {
                        if (input.messages) {
                            for (const msg of input.messages) {
                                seenMessageIds.add(msg.id)
                            }
                        }
                    },
                })

                const appendedEvents = finalizeRunEvents(currentEvents, {
                    stopRequested: this.runningThreads.get(threadId)?.stopRequested || false,
                })
                for (const event of appendedEvents) {
                    subject.next(event)
                }

                this.saveEvents(threadId, runId, agent.agentId || "default", currentEvents)
                this.saveMessages(threadId, runId, agent.messages || [])
            } catch (error) {
                const interruptionMessage = error instanceof Error ? error.message : String(error)
                const appendedEvents = finalizeRunEvents(currentEvents, {
                    stopRequested: this.runningThreads.get(threadId)?.stopRequested || false,
                    interruptionMessage,
                })
                for (const event of appendedEvents) {
                    subject.next(event)
                }

                if (currentEvents.length > 0) {
                    this.saveEvents(threadId, runId, agent.agentId || "default", currentEvents)
                    this.saveMessages(threadId, runId, agent.messages || [])
                }
            } finally {
                this.runningThreads.delete(threadId)
                subject.complete()
            }
        }

        runAgent()
        return subject.asObservable()
    }

    connect(request: ConnectRequest): Observable<any> {
        const {threadId} = request
        const subject = new ReplaySubject<any>(Infinity)

        const events = this.getThreadEventsFromDB(threadId)
        const compacted = compactEvents(events)

        for (const event of compacted) {
            subject.next(event)
        }

        const running = this.runningThreads.get(threadId)
        if (running) {
            subject.complete()
        } else {
            subject.complete()
        }

        return subject.asObservable()
    }

    isRunning(request: ConnectRequest): Promise<boolean> {
        return Promise.resolve(this.runningThreads.has(request.threadId))
    }

    stop(request: ConnectRequest): Promise<boolean> {
        const state = this.runningThreads.get(request.threadId)
        if (!state) return Promise.resolve(false)
        if (state.stopRequested) return Promise.resolve(false)

        state.stopRequested = true
        try {
            state.agent.abortRun()
            return Promise.resolve(true)
        } catch (error) {
            console.error("Failed to abort agent run", error)
            return Promise.resolve(false)
        }
    }

    listThreads(): ThreadRecord[] {
        const rows = this.db
            .prepare(
                `SELECT thread_id, agent_id, name, title, archived, created_at, updated_at
                 FROM threads
                 WHERE archived = 0
                 ORDER BY updated_at DESC`
            )
            .all() as any[]

        return rows.map((row) => ({
            id: row.thread_id,
            name: row.name,
            title: row.title || null,
            agentId: row.agent_id,
            archived: !!row.archived,
            createdAt: row.created_at,
            updatedAt: row.updated_at,
        }))
    }

    getThreadMessages(threadId: string): any[] {
        const row = this.db
            .prepare(
                `SELECT messages_data
                 FROM thread_messages
                 WHERE thread_id = ?
                 ORDER BY id DESC
                 LIMIT 1`
            )
            .get(threadId) as any

        if (!row) return []
        try {
            return JSON.parse(row.messages_data)
        } catch {
            return []
        }
    }

    getThreadEvents(threadId: string): any[] {
        const events = this.getThreadEventsFromDB(threadId)
        return compactEvents(events)
    }

    getThreadState(threadId: string): any {
        const events = this.getThreadEvents(threadId)
        for (let i = events.length - 1; i >= 0; i--) {
            if (events[i].type === EventType.STATE_SNAPSHOT) {
                return events[i].snapshot || null
            }
        }
        return null
    }

    clearThreads(): void {
        this.db.exec("DELETE FROM thread_events")
        this.db.exec("DELETE FROM thread_messages")
        this.db.exec("DELETE FROM threads")
    }

    deleteThread(threadId: string): void {
        const transaction = this.db.transaction(() => {
            this.db.prepare("DELETE FROM thread_events WHERE thread_id = ?").run(threadId)
            this.db.prepare("DELETE FROM thread_messages WHERE thread_id = ?").run(threadId)
            this.db.prepare("DELETE FROM threads WHERE thread_id = ?").run(threadId)
        })
        transaction()
    }

    updateThreadTitle(threadId: string, title: string): void {
        this.db.prepare("UPDATE threads SET title = ?, updated_at = datetime('now') WHERE thread_id = ?").run(title, threadId)
    }

    private ensureThread(threadId: string, agentId: string): void {
        const existing = this.db.prepare("SELECT thread_id FROM threads WHERE thread_id = ?").get(threadId)
        if (!existing) {
            this.db.prepare("INSERT INTO threads (thread_id, agent_id) VALUES (?, ?)").run(threadId, agentId)
        } else {
            this.db.prepare("UPDATE threads SET updated_at = datetime('now') WHERE thread_id = ?").run(threadId)
        }
    }

    private saveEvents(threadId: string, runId: string, agentId: string, events: any[]): void {
        const stmt = this.db.prepare(
            "INSERT INTO thread_events (thread_id, run_id, agent_id, event_data) VALUES (?, ?, ?, ?)"
        )
        const insert = this.db.transaction((events: any[]) => {
            for (const event of events) {
                stmt.run(threadId, runId, agentId, JSON.stringify(event))
            }
        })
        insert(events)
    }

    private saveMessages(threadId: string, runId: string, messages: any[]): void {
        this.db
            .prepare("INSERT INTO thread_messages (thread_id, run_id, messages_data) VALUES (?, ?, ?)")
            .run(threadId, runId, JSON.stringify(messages))
    }

    private getThreadEventsFromDB(threadId: string): any[] {
        const rows = this.db
            .prepare(
                `SELECT event_data
                 FROM thread_events
                 WHERE thread_id = ?
                 ORDER BY id ASC`
            )
            .all(threadId) as any[]

        return rows.map((row) => {
            try {
                return JSON.parse(row.event_data)
            } catch {
                return null
            }
        }).filter(Boolean)
    }
}
