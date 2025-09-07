// MongoDB initialization script for FTT Agent
// This script runs when the MongoDB container starts for the first time

// Switch to the ftt_agent database
db = db.getSiblingDB('ftt_agent');

// Create collections with validation
db.createCollection('conversations', {
  validator: {
    $jsonSchema: {
      bsonType: 'object',
      required: ['conversation_id', 'user_id', 'started_at', 'messages'],
      properties: {
        conversation_id: {
          bsonType: 'string',
          description: 'Unique conversation identifier'
        },
        user_id: {
          bsonType: 'string',
          description: 'User identifier'
        },
        started_at: {
          bsonType: 'date',
          description: 'Conversation start timestamp'
        },
        messages: {
          bsonType: 'array',
          description: 'Array of conversation messages',
          items: {
            bsonType: 'object',
            required: ['role', 'content', 'timestamp'],
            properties: {
              role: {
                bsonType: 'string',
                enum: ['user', 'assistant', 'system', 'tool'],
                description: 'Message role'
              },
              content: {
                bsonType: 'string',
                description: 'Message content'
              },
              timestamp: {
                bsonType: 'date',
                description: 'Message timestamp'
              }
            }
          }
        },
        metadata: {
          bsonType: 'object',
          description: 'Conversation metadata',
          properties: {
            status: {
              bsonType: 'string',
              description: 'Conversation status'
            },
            tags: {
              bsonType: 'array',
              description: 'Conversation tags',
              items: {
                bsonType: 'string'
              }
            }
          }
        }
      }
    }
  }
});

// Create indexes for better performance
db.conversations.createIndex({ 'conversation_id': 1 }, { unique: true });
db.conversations.createIndex({ 'user_id': 1 });
db.conversations.createIndex({ 'started_at': 1 });
db.conversations.createIndex({ 'metadata.status': 1 });
db.conversations.createIndex({ 'metadata.tags': 1 });

print('FTT Agent MongoDB initialization completed successfully!');