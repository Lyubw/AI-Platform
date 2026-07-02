export const businessNodePresets = [
  {
    key: 'query_order',
    title: 'Query Order',
    description: 'Query order status from platform API',
    baseBlockType: 'http-request',
    preset: {
      method: 'GET',
      url: '{{PLATFORM_API}}/internal/orders/{{order_id}}',
      headers: {
        Authorization: 'Bearer {{PLATFORM_TOKEN}}',
      },
    },
  },
  {
    key: 'create_ticket',
    title: 'Create Ticket',
    description: 'Create a support ticket from agent output',
    baseBlockType: 'http-request',
    preset: {
      method: 'POST',
      url: '{{PLATFORM_API}}/internal/tickets',
      headers: {
        Authorization: 'Bearer {{PLATFORM_TOKEN}}',
      },
    },
  },
]
